"""Model v3: + patient-history features, XGBoost + LightGBM + CatBoost average, calibration check, cost threshold.
Compared with Phase I and v2 on the same untouched patient-level test set.  Writes models/readmission_v3.joblib, results/improvement_v3.json"""
import json, time, warnings
import numpy as np, pandas as pd, joblib
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, f1_score
from xgboost import XGBClassifier
import lightgbm as lgb
from catboost import CatBoostClassifier
import common

warnings.filterwarnings("ignore")
t0 = time.time(); SEED = common.SEED
OUT = common.ROOT / "models"; RES = common.ROOT / "results"
D = common.load(); XH, y, tr, va, te = D["XH"], D["y"], D["tr"], D["va"], D["te"]
groups = D["meta"].patient_nbr.values; Xv = XH.values
prev = json.load(open(RES / "improvement.json"))
COST = prev["cost_ratio_assumed"]

# ---- reference models: Phase I (XGB, no rebalancing) and v2 (tuned XGB), both on the original 207 features
_, base_te, base_va = common.train_predict(D, "XGB", "none")
v2 = joblib.load(OUT / "readmission_v2.joblib")
base_cols = v2["columns"]
v2_te = v2["xgb"].predict_proba(D["X"][base_cols].values[te])[:, 1]

# ---- v3 members
bp = prev["best_params"]
xgb = XGBClassifier(n_estimators=int(bp["n_estimators"]), max_depth=int(bp["max_depth"]), learning_rate=bp["learning_rate"], subsample=bp["subsample"],
                    colsample_bytree=bp["colsample_bytree"], min_child_weight=bp["min_child_weight"], reg_lambda=bp["reg_lambda"], gamma=bp["gamma"],
                    n_jobs=-1, random_state=SEED, eval_metric="logloss").fit(Xv[tr], y[tr])
lgbm = lgb.LGBMClassifier(n_estimators=600, learning_rate=0.02, num_leaves=31, min_child_samples=40, subsample=0.8, subsample_freq=1,
                          colsample_bytree=0.6, reg_lambda=10, random_state=SEED, n_jobs=-1, verbose=-1).fit(Xv[tr], y[tr])
cat = CatBoostClassifier(iterations=700, learning_rate=0.04, depth=6, l2_leaf_reg=8, random_seed=SEED, verbose=0, thread_count=-1).fit(Xv[tr], y[tr])
members = [xgb, lgbm, cat]
avg = lambda idx: np.mean([m.predict_proba(Xv[idx])[:, 1] for m in members], axis=0)
raw_va, raw_te = avg(va), avg(te)
for n, m in zip(["xgboost", "lightgbm", "catboost"], members):
    print(f"{n:9s} val {roc_auc_score(y[va], m.predict_proba(Xv[va])[:, 1]):.4f} test {roc_auc_score(y[te], m.predict_proba(Xv[te])[:, 1]):.4f}")
print(f"average   val {roc_auc_score(y[va], raw_va):.4f} test {roc_auc_score(y[te], raw_te):.4f}", flush=True)

# ---- calibration choice + cost threshold on disjoint validation halves
ia, ib = next(GroupShuffleSplit(1, test_size=0.5, random_state=SEED).split(va, groups=groups[va]))
cands = {"none": common.Ident(), "platt": common.Platt().fit(raw_va[ia], y[va][ia])}
cal_name = min(cands, key=lambda k: brier_score_loss(y[va][ib], cands[k].predict(raw_va[ib])))
cal = cands[cal_name]; cal_va, cal_te = cal.predict(raw_va), cal.predict(raw_te)
grid = np.round(np.arange(0.02, 0.61, 0.01), 2)


def counts(p, yt, t):
    pr = p >= t; return [int((pr & (yt == 1)).sum()), int((pr & (yt == 0)).sum()), int((~pr & (yt == 1)).sum()), int((~pr & (yt == 0)).sum())]


cost = lambda c: (c[2] * COST + c[1]) / sum(c)
yb = y[va][ib]
thr_cost = float(grid[np.argmin([cost(counts(cal_va[ib], yb, t)) for t in grid])])
thr_f1 = float(grid[np.argmax([f1_score(yb, (cal_va[ib] >= t).astype(int), zero_division=0) for t in grid])])
yt = y[te]


def ece(p, yy):
    q = pd.qcut(p, 10, duplicates="drop"); g = pd.DataFrame({"p": p, "y": yy, "q": q}).groupby("q", observed=True).agg(p=("p", "mean"), y=("y", "mean"), n=("p", "size"))
    return float((g.n * (g.p - g.y).abs()).sum() / g.n.sum())


def block(p, t):
    c = counts(p, yt, t); tp, fp, fn, tn = c
    return dict(roc_auc=roc_auc_score(yt, p), pr_auc=average_precision_score(yt, p), brier=brier_score_loss(yt, p), ece=ece(p, yt), threshold=t,
                recall=tp / max(tp + fn, 1), precision=tp / max(tp + fp, 1), flagged=(tp + fp) / len(yt), cost_per_patient=cost(c))


# own cost-optimal thresholds for the reference models (validation-chosen, fair comparison)
def own_thr(pv): return float(grid[np.argmin([cost(counts(pv[ib], yb, t)) for t in grid])])
v2_va = v2["xgb"].predict_proba(D["X"][base_cols].values[va])[:, 1]

rng = np.random.RandomState(SEED); ug = np.unique(groups[te]); gi = {u: np.where(groups[te] == u)[0] for u in ug}
d = {k: [] for k in ("p1_auc", "p1_pr", "v2_auc", "v2_pr")}
for _ in range(400):
    ii = np.concatenate([gi[u] for u in rng.choice(ug, len(ug), True)])
    if yt[ii].min() == yt[ii].max(): continue
    a, b = roc_auc_score(yt[ii], cal_te[ii]), average_precision_score(yt[ii], cal_te[ii])
    d["p1_auc"].append(a - roc_auc_score(yt[ii], base_te[ii])); d["p1_pr"].append(b - average_precision_score(yt[ii], base_te[ii]))
    d["v2_auc"].append(a - roc_auc_score(yt[ii], v2_te[ii])); d["v2_pr"].append(b - average_precision_score(yt[ii], v2_te[ii]))
ci = lambda a: [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]

res = dict(cost_ratio_assumed=COST, calibrator=cal_name, thresholds=dict(cost=thr_cost, f1=thr_f1), n_test=int(len(yt)), n_pos=int(yt.sum()),
           member_auc={n: float(roc_auc_score(yt, m.predict_proba(Xv[te])[:, 1])) for n, m in zip(["xgboost", "lightgbm", "catboost"], members)},
           phase1=block(base_te, 0.5), phase1_cost=block(base_te, own_thr(base_va)), v2=block(v2_te, own_thr(v2_va)), v3=block(cal_te, thr_cost),
           delta_vs_phase1=dict(auc=float(roc_auc_score(yt, cal_te) - roc_auc_score(yt, base_te)), auc_ci=ci(d["p1_auc"]),
                                pr=float(average_precision_score(yt, cal_te) - average_precision_score(yt, base_te)), pr_ci=ci(d["p1_pr"])),
           delta_vs_v2=dict(auc=float(roc_auc_score(yt, cal_te) - roc_auc_score(yt, v2_te)), auc_ci=ci(d["v2_auc"]),
                            pr=float(average_precision_score(yt, cal_te) - average_precision_score(yt, v2_te)), pr_ci=ci(d["v2_pr"])),
           curve=dict(t=grid.tolist(), v3=[counts(cal_te, yt, t) for t in grid], phase1=[counts(base_te, yt, t) for t in grid], v2=[counts(v2_te, yt, t) for t in grid]))
res["calibration"] = {}
for nm, p in [("phase1", base_te), ("v3", cal_te)]:
    q = pd.qcut(p, 10, duplicates="drop"); g = pd.DataFrame({"p": p, "y": yt, "q": q}).groupby("q", observed=True).agg(p=("p", "mean"), y=("y", "mean"))
    res["calibration"][nm] = dict(pred=g.p.tolist(), obs=g.y.tolist())
res["subgroups_v3"] = common.subgroup_table((cal_te >= thr_cost).astype(int), yt, D["meta"].iloc[te].reset_index(drop=True)).to_dict("records")

# ---- artifact
num = ["age_num", "time_in_hospital", "num_lab_procedures", "num_procedures", "num_medications", "number_outpatient", "number_emergency", "number_inpatient", "number_diagnoses", "prior_enc", "prior_los_sum"]
ref = {}
for c in num:
    e = np.unique(np.quantile(XH.iloc[tr][c], np.linspace(0, 1, 11)))
    if len(e) < 3: continue
    e[0], e[-1] = -np.inf, np.inf
    ref[c] = dict(edges=e.tolist(), props=(np.histogram(XH.iloc[tr][c], e)[0] / len(tr)).tolist())
art = dict(version="3.0", trained_at=time.strftime("%Y-%m-%d %H:%M:%S"), members=members, xgb=xgb, iso=cal, columns=list(XH.columns), top_specialties=D["top_specialties"],
           thr_cost=thr_cost, thr_f1=thr_f1, cost_ratio=COST, levels=dict(medium=float(np.percentile(cal_va, 50)), high=float(np.percentile(cal_va, 80))),
           drift_ref=ref, base_rate=float(y[tr].mean()), metrics=res["v3"])
joblib.dump(art, OUT / "readmission_v3.joblib")
json.dump(res, open(RES / "improvement_v3.json", "w"), indent=1, default=float)
r1, r2, r3 = res["phase1"], res["v2"], res["v3"]
print(f"\nROC-AUC  phase1 {r1['roc_auc']:.4f}  v2 {r2['roc_auc']:.4f}  v3 {r3['roc_auc']:.4f}")
print(f"PR-AUC   phase1 {r1['pr_auc']:.4f}  v2 {r2['pr_auc']:.4f}  v3 {r3['pr_auc']:.4f}")
print(f"v3 vs phase1 dAUC {res['delta_vs_phase1']['auc']:+.4f} CI {np.round(res['delta_vs_phase1']['auc_ci'],4)}   v3 vs v2 dAUC {res['delta_vs_v2']['auc']:+.4f} CI {np.round(res['delta_vs_v2']['auc_ci'],4)}")
print(f"cost/pt at own best threshold: phase1 {res['phase1_cost']['cost_per_patient']:.4f}  v2 {r2['cost_per_patient']:.4f}  v3 {r3['cost_per_patient']:.4f}   (flag nobody = {yt.mean()*COST:.4f})")
print(f"v3 @ thr {thr_cost}: recall {r3['recall']:.3f} precision {r3['precision']:.3f} flagged {r3['flagged']:.3f}  calibrator={cal_name}  ECE {r3['ece']:.4f}   time {time.time()-t0:.0f}s")

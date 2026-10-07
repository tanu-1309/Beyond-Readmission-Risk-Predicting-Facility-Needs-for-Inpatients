"""Model v2: grouped-CV tuning, XGBoost+LR ensemble, isotonic calibration, cost-based threshold.
Writes models/readmission_v2.joblib and results/improvement.json (used by the web app)."""
import json, time, warnings
import numpy as np, pandas as pd, joblib
from scipy.stats import loguniform, randint, uniform
from sklearn.model_selection import RandomizedSearchCV, GroupKFold, GroupShuffleSplit
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, f1_score
from xgboost import XGBClassifier
import common

warnings.filterwarnings("ignore")
t0 = time.time()
SEED = common.SEED
COST_FN_OVER_FP = 5.0          # ASSUMPTION: a missed readmission costs 5x an unnecessary follow-up call; clinicians must set this (adjustable in the web app)
OUT = common.ROOT / "models"; OUT.mkdir(exist_ok=True)
D = common.load()
X, y, tr, va, te = D["X"], D["y"], D["tr"], D["va"], D["te"]
groups = D["meta"].patient_nbr.values
Xv = X.values

# ---------------- baseline (the Phase I model)
base_m, base_te, base_va = common.train_predict(D, "XGB", "none")

# ---------------- 1. tune XGBoost with patient-grouped CV on the training set only
search = RandomizedSearchCV(
    XGBClassifier(eval_metric="logloss", n_jobs=-1, random_state=SEED, tree_method="hist"),
    dict(n_estimators=randint(150, 600), max_depth=randint(2, 7), learning_rate=loguniform(0.02, 0.12),
         subsample=uniform(0.6, 0.4), colsample_bytree=uniform(0.5, 0.5), min_child_weight=randint(1, 20),
         reg_lambda=loguniform(0.5, 20), gamma=uniform(0, 2)),
    n_iter=16, scoring="roc_auc", cv=GroupKFold(n_splits=3), random_state=SEED, n_jobs=1, refit=True)
search.fit(Xv[tr], y[tr], groups=groups[tr])
xgb = search.best_estimator_
print("best params", search.best_params_, "cv auc %.4f" % search.best_score_, flush=True)

# ---------------- 2. logistic regression partner and ensemble weight (chosen on validation)
sc = StandardScaler().fit(Xv[tr])
lr = LogisticRegression(max_iter=3000, C=0.5).fit(sc.transform(Xv[tr]), y[tr])
pv_x, pv_l = xgb.predict_proba(Xv[va])[:, 1], lr.predict_proba(sc.transform(Xv[va]))[:, 1]
pt_x, pt_l = xgb.predict_proba(Xv[te])[:, 1], lr.predict_proba(sc.transform(Xv[te]))[:, 1]
ws = [1.0, 0.8, 0.7, 0.5, 0.3]
w = max(ws, key=lambda a: roc_auc_score(y[va], a * pv_x + (1 - a) * pv_l))
blend = lambda px, pl: w * px + (1 - w) * pl
raw_va, raw_te = blend(pv_x, pv_l), blend(pt_x, pt_l)

# ---------------- 3. calibration + threshold use two disjoint patient halves of validation
gss = GroupShuffleSplit(1, test_size=0.5, random_state=SEED)
ia, ib = next(gss.split(va, groups=groups[va]))      # ia: calibrate, ib: choose threshold
yb_cal = y[va][ia]
cands = {"none": common.Ident(), "platt": common.Platt().fit(raw_va[ia], yb_cal), "isotonic": IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(raw_va[ia], yb_cal)}
cal_name = min(cands, key=lambda k: brier_score_loss(y[va][ib], cands[k].predict(raw_va[ib])))
iso = cands[cal_name]
print("calibrator chosen:", cal_name, {k: round(brier_score_loss(y[va][ib], c.predict(raw_va[ib])), 5) for k, c in cands.items()}, flush=True)
cal_va, cal_te = iso.predict(raw_va), iso.predict(raw_te)


def ece(p, yt, bins=10):
    q = pd.qcut(p, bins, duplicates="drop")
    g = pd.DataFrame({"p": p, "y": yt, "q": q}).groupby("q", observed=True).agg(p=("p", "mean"), y=("y", "mean"), n=("p", "size"))
    return float((g.n * (g.p - g.y).abs()).sum() / g.n.sum())


grid = np.round(np.arange(0.02, 0.61, 0.01), 2)


def counts(p, yt, t):
    pr = p >= t; return int((pr & (yt == 1)).sum()), int((pr & (yt == 0)).sum()), int((~pr & (yt == 1)).sum()), int((~pr & (yt == 0)).sum())


def cost_per_pt(c, ratio=COST_FN_OVER_FP):
    tp, fp, fn, tn = c; return (fn * ratio + fp) / (tp + fp + fn + tn)


yb = y[va][ib]
thr_cost = float(grid[np.argmin([cost_per_pt(counts(cal_va[ib], yb, t)) for t in grid])])
thr_f1 = float(grid[np.argmax([f1_score(yb, (cal_va[ib] >= t).astype(int), zero_division=0) for t in grid])])
yt = y[te]
base_thr_cost = float(grid[np.argmin([cost_per_pt(counts(base_va[ib], yb, t)) for t in grid])])

# ---------------- 4. evaluate on the untouched patient-level test set
rng = np.random.RandomState(SEED)
ug = np.unique(groups[te]); gi = {u: np.where(groups[te] == u)[0] for u in ug}
d_auc, d_pr = [], []
for _ in range(300):
    ii = np.concatenate([gi[u] for u in rng.choice(ug, len(ug), True)])
    if yt[ii].min() == yt[ii].max(): continue
    d_auc.append(roc_auc_score(yt[ii], cal_te[ii]) - roc_auc_score(yt[ii], base_te[ii]))
    d_pr.append(average_precision_score(yt[ii], cal_te[ii]) - average_precision_score(yt[ii], base_te[ii]))
ci = lambda a: [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]


def block(p, t):
    tp, fp, fn, tn = counts(p, yt, t)
    return dict(roc_auc=roc_auc_score(yt, p), pr_auc=average_precision_score(yt, p), brier=brier_score_loss(yt, p), ece=ece(p, yt),
                threshold=t, recall=tp / max(tp + fn, 1), precision=tp / max(tp + fp, 1), flagged=(tp + fp) / len(yt), cost_per_patient=cost_per_pt((tp, fp, fn, tn)))


bt = float(grid[np.argmax([f1_score(y[va], (base_va >= t).astype(int), zero_division=0) for t in grid])])
res = dict(
    cost_ratio_assumed=COST_FN_OVER_FP, best_params={k: (float(v) if isinstance(v, (float, np.floating)) else int(v)) for k, v in search.best_params_.items()},
    cv_auc=float(search.best_score_), ensemble_weight_xgb=w,
    baseline=block(base_te, bt), baseline_cost=block(base_te, base_thr_cost), v2_raw=block(raw_te, thr_f1), v2=block(cal_te, thr_cost), v2_at_f1=block(cal_te, thr_f1),
    delta_auc=float(roc_auc_score(yt, cal_te) - roc_auc_score(yt, base_te)), delta_auc_ci=ci(d_auc),
    delta_prauc=float(average_precision_score(yt, cal_te) - average_precision_score(yt, base_te)), delta_prauc_ci=ci(d_pr),
    thresholds=dict(cost=thr_cost, f1=thr_f1),
    curve=dict(t=grid.tolist(), v2=[counts(cal_te, yt, t) for t in grid], baseline=[counts(base_te, yt, t) for t in grid]),
    n_test=int(len(yt)), n_pos=int(yt.sum()))
for name, p in [("baseline", base_te), ("v2", cal_te)]:
    q = pd.qcut(p, 10, duplicates="drop"); g = pd.DataFrame({"p": p, "y": yt, "q": q}).groupby("q", observed=True).agg(p=("p", "mean"), y=("y", "mean"))
    res.setdefault("calibration", {})[name] = dict(pred=g.p.tolist(), obs=g.y.tolist())
sg = common.subgroup_table((cal_te >= thr_cost).astype(int), yt, D["meta"].iloc[te].reset_index(drop=True))
res["calibrator"] = cal_name
res["subgroups_v2"] = sg.to_dict("records")

# ---------------- 5. save artifact (scoring service + drift reference)
num = ["age_num", "time_in_hospital", "num_lab_procedures", "num_procedures", "num_medications", "number_outpatient", "number_emergency", "number_inpatient", "number_diagnoses"]
ref = {}
for c in num:
    edges = np.unique(np.quantile(X.iloc[tr][c], np.linspace(0, 1, 11)))
    edges[0], edges[-1] = -np.inf, np.inf
    ref[c] = dict(edges=edges.tolist(), props=(np.histogram(X.iloc[tr][c], edges)[0] / len(tr)).tolist())
levels = dict(medium=float(np.percentile(cal_va, 50)), high=float(np.percentile(cal_va, 80)))
art = dict(version="2.0", trained_at=time.strftime("%Y-%m-%d %H:%M:%S"), xgb=xgb, lr=lr, scaler=sc, w=w, iso=iso, columns=list(X.columns),
           top_specialties=D["top_specialties"], thr_cost=thr_cost, thr_f1=thr_f1, cost_ratio=COST_FN_OVER_FP, levels=levels,
           drift_ref=ref, base_rate=float(y[tr].mean()), metrics=res["v2"])
joblib.dump(art, OUT / "readmission_v2.joblib")
json.dump(res, open(common.ROOT / "results" / "improvement.json", "w"), indent=1, default=float)
b, v = res["baseline"], res["v2"]
print(f"\nBaseline : AUC {b['roc_auc']:.3f} PR {b['pr_auc']:.3f} Brier {b['brier']:.4f} ECE {b['ece']:.4f}")
print(f"v2 (cal) : AUC {v['roc_auc']:.3f} PR {v['pr_auc']:.3f} Brier {v['brier']:.4f} ECE {v['ece']:.4f}")
print(f"dAUC {res['delta_auc']:+.4f} CI {res['delta_auc_ci']}  dPR {res['delta_prauc']:+.4f} CI {res['delta_prauc_ci']}")
print(f"cost thr {thr_cost}: recall {v['recall']:.3f} prec {v['precision']:.3f} flagged {v['flagged']:.3f} cost/pt {v['cost_per_patient']:.3f}  (baseline @F1 thr {bt}: cost/pt {b['cost_per_patient']:.3f})")
print("baseline @own cost thr", base_thr_cost, {k: round(v, 3) for k, v in res["baseline_cost"].items()})
print("weight xgb", w, "time %.0fs" % (time.time() - t0))

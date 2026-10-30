"""Post-acute care need (facility vs home) predicted at ADMISSION.
Run: python code/postacute/run_postacute.py  -> results/postacute/*.json, models/postacute_model.joblib
Target 1 = discharged to a facility (hospital transfer, skilled nursing, intermediate care, rehab, long-term care, ...); 0 = home or home with health service.
Other dispositions (left against advice, death/hospice, unknown) are outside the question and excluded."""
import json, sys, time
from pathlib import Path
import numpy as np, pandas as pd, joblib, shap
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common
from features import build, block_columns
FACILITY = {2, 3, 4, 5, 22, 23, 24, 27, 28, 29, 30}; HOME = {1, 6, 8}
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, precision_recall_curve
from xgboost import XGBClassifier
from imblearn.over_sampling import SMOTE

OUT = common.ROOT / "results/postacute"; OUT.mkdir(parents=True, exist_ok=True)
SEED = common.SEED
D = common.load(); raw = D["raw"]
usable = raw.discharge_disposition_id.isin(FACILITY | HOME).values
y = raw.discharge_disposition_id.isin(FACILITY).astype(int).values
tr, va, te = [np.intersect1d(D[k], np.where(usable)[0]) for k in ("tr", "va", "te")]
X, top_spec = build(raw); cols = list(X.columns)
assert not {"time_in_hospital", "num_lab_procedures", "num_medications", "discharge_disposition_id", "readmitted"} & set(cols)
assert not set(raw.patient_nbr.values[tr]) & set(raw.patient_nbr.values[te])
print("features", len(cols), "| prevalence train/val/test", y[tr].mean().round(3), y[va].mean().round(3), y[te].mean().round(3), flush=True)


def model(name, weighted=False, spw=1.0):
    if name == "LR": return LogisticRegression(max_iter=3000, class_weight="balanced" if weighted else None)
    if name == "RF": return RandomForestClassifier(n_estimators=300, min_samples_leaf=10, n_jobs=-1, random_state=SEED, class_weight="balanced_subsample" if weighted else None)
    return XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", n_jobs=-1, random_state=SEED, scale_pos_weight=spw if weighted else 1.0)


def fit_predict(name, strategy, cols_=None, tr_=tr):
    c = cols_ or cols; A = X[c].values; spw = (y[tr_] == 0).sum() / (y[tr_] == 1).sum()
    Xt, yt = A[tr_], y[tr_]
    sc = StandardScaler().fit(Xt) if name == "LR" else None
    f = (lambda a: sc.transform(a)) if sc else (lambda a: a)
    if strategy == "SMOTE": Xt, yt = SMOTE(random_state=SEED).fit_resample(Xt, yt)
    m = model(name, strategy == "class_weight", spw).fit(f(Xt), yt)
    return m, f, m.predict_proba(f(A[va]))[:, 1], m.predict_proba(f(A[te]))[:, 1]


def best_thr(p, yy):                         # threshold that maximises F1 on validation data
    pr, rc, th = precision_recall_curve(yy, p); f1 = 2 * pr * rc / np.maximum(pr + rc, 1e-9)
    return float(th[np.argmax(f1[:-1])])


def metrics(p, yy, thr):
    f = p >= thr
    return dict(roc_auc=float(roc_auc_score(yy, p)), pr_auc=float(average_precision_score(yy, p)), brier=float(brier_score_loss(yy, p)), threshold=float(thr),
                flagged=float(f.mean()), recall=float(yy[f].sum() / yy.sum()), precision=float(yy[f].mean()) if f.any() else 0.0, accuracy=float((f == yy).mean()))


yt_, yv_ = y[te], y[va]
res = {"prevalence": dict(train=float(y[tr].mean()), val=float(y[va].mean()), test=float(y[te].mean())), "n": dict(train=len(tr), val=len(va), test=len(te)), "n_features": len(cols)}

# ---- A. three baseline models, paper protocol (0.5 threshold) and tuned threshold
A = {}
for nm in ("LR", "RF", "XGB"):
    t0 = time.time(); _, _, pv, pt = fit_predict(nm, "none")
    A[nm] = dict(at_0_5=metrics(pt, yt_, 0.5), tuned=metrics(pt, yt_, best_thr(pv, yv_)))
    print(nm, "auc %.3f" % A[nm]["tuned"]["roc_auc"], "%.0fs" % (time.time() - t0), flush=True)
res["models"] = A
# trivial reference: admission type + age only
_, _, pv, pt = fit_predict("LR", "none", block_columns(cols, ["basic"])[:])
res["simple_reference"] = dict(name="LR on demographics + admission details only", **metrics(pt, yt_, best_thr(pv, yv_)))

# ---- B. imbalance strategies on XGBoost
B = {}
for s in ("none", "class_weight", "SMOTE"):
    _, _, pv, pt = fit_predict("XGB", s)
    B[s] = dict(at_0_5=metrics(pt, yt_, 0.5), tuned=metrics(pt, yt_, best_thr(pv, yv_)))
res["imbalance"] = B

# ---- C. feature-block ablation (XGB, none)
C = {}
for label, blocks in [("Demographics + admission details", ["basic"]), ("+ prior visits and earlier stays", ["basic", "utilization"]), ("+ working diagnosis and admitting specialty", ["basic", "utilization", "clinical"]),
                      ("Without diagnosis and specialty", ["basic", "utilization"])]:
    cs = block_columns(cols, blocks); _, _, pv, pt = fit_predict("XGB", "none", cs)
    C[label] = dict(n_features=len(cs), **metrics(pt, yt_, best_thr(pv, yv_)))
res["ablation"] = C

# ---- D. final model: XGBoost (no resampling) + isotonic calibration on validation, threshold for a fixed bed-planning load
m, f, pv, pt = fit_predict("XGB", "none")
iso = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(pv, yv_)
pv_c, pt_c = iso.predict(pv), iso.predict(pt)
thr = best_thr(pv_c, yv_)
res["final"] = dict(raw=metrics(pt, yt_, best_thr(pv, yv_)), calibrated=metrics(pt_c, yt_, thr), threshold=thr)
# calibration deciles and capacity curve
q = pd.qcut(pd.Series(pt_c).rank(method="first"), 10, labels=False)
res["calibration"] = [dict(pred=float(pt_c[q == b].mean()), obs=float(yt_[q == b].mean())) for b in range(10)]
order = np.argsort(-pt_c); cum = np.cumsum(yt_[order])
res["capacity_curve"] = [dict(share=s, precision=float(cum[int(s * len(pt_c)) - 1] / int(s * len(pt_c))), caught=float(cum[int(s * len(pt_c)) - 1] / yt_.sum())) for s in (0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5)]
rng = np.random.default_rng(SEED); pat = raw.patient_nbr.values[te]; up = np.unique(pat); idx = {p: np.where(pat == p)[0] for p in up}
bs = []
for _ in range(300):
    ii = np.concatenate([idx[p] for p in rng.choice(up, len(up))]); bs.append(roc_auc_score(yt_[ii], pt_c[ii]))
res["final"]["auc_ci"] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]

# ---- E. subgroup audit at the chosen threshold
meta = D["meta"].iloc[te].reset_index(drop=True); flag = pt_c >= thr; rows = []
for g, col in [("age", "age_group"), ("gender", "gender"), ("race", "race_grp")]:
    for lvl in sorted(meta[col].unique()):
        mk = (meta[col] == lvl).values
        if mk.sum() < 50 or yt_[mk].sum() < 5: continue
        rows.append(dict(attribute=g, group=str(lvl), n=int(mk.sum()), facility_n=int(yt_[mk].sum()), flagged=float(flag[mk].mean()), recall=float(flag[mk & (yt_ == 1)].sum() / yt_[mk].sum()),
                         fpr=float(flag[mk & (yt_ == 0)].sum() / max((yt_[mk] == 0).sum(), 1)), mean_pred=float(pt_c[mk].mean()), observed=float(yt_[mk].mean())))
res["subgroups"] = rows

# ---- F. SHAP
ex = shap.TreeExplainer(m); sv = ex.shap_values(X[cols].values[te[:3000]])
imp = pd.Series(np.abs(sv).mean(0), index=cols).sort_values(ascending=False)[:12]
res["shap_top"] = [dict(feature=k, mean_abs=float(v)) for k, v in imp.items()]

json.dump(res, open(OUT / "postacute_results.json", "w"), indent=1)
joblib.dump(dict(model=m, iso=iso, columns=cols, top_spec=top_spec, thr=thr, levels=dict(high=float(np.quantile(pt_c, 0.80)), medium=float(np.quantile(pt_c, 0.50))),
                 base_rate=float(y[tr].mean()), metrics=res["final"], trained_at=time.strftime("%Y-%m-%d")), common.ROOT / "models/postacute_model.joblib")
print(json.dumps({k: res[k] for k in ("models", "final", "ablation", "simple_reference")}, indent=1)[:5000])

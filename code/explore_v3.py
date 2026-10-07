"""Exploration: which extra features / models actually help? (validation AUC drives choices; test reported once at the end)"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score
from xgboost import XGBClassifier
import lightgbm as lgb
from catboost import CatBoostClassifier
import common

D = common.load(); raw, X, y, tr, va, te = D["raw"], D["X"], D["y"], D["tr"], D["va"], D["te"]


def history_features(raw):
    g = raw[["patient_nbr", "encounter_id", "time_in_hospital", "readmitted"]].copy()
    g["pos"] = np.arange(len(g)); g["y"] = (g.readmitted == "<30").astype(int)
    g = g.sort_values(["patient_nbr", "encounter_id"])
    grp = g.groupby("patient_nbr")
    g["prior_enc"] = grp.cumcount()
    g["prior_bounce"] = grp.y.cumsum() - g.y                       # earlier encounters that were followed by a <30d return
    g["prev_was_bounce"] = grp.y.shift(1).fillna(0)
    g["prior_los_sum"] = grp.time_in_hospital.cumsum() - g.time_in_hospital
    return g.sort_values("pos")[["prior_enc", "prior_bounce", "prev_was_bounce", "prior_los_sum"]].reset_index(drop=True)


def engineered(raw, X):
    f = pd.DataFrame(index=X.index)
    f["total_prior_visits"] = raw.number_outpatient + raw.number_emergency + raw.number_inpatient
    f["meds_per_day"] = raw.num_medications / raw.time_in_hospital
    f["labs_per_day"] = raw.num_lab_procedures / raw.time_in_hospital
    f["procs_per_dx"] = raw.num_procedures / raw.number_diagnoses
    med = raw[common.MED_COLS]
    f["n_meds_active"] = (med != "No").sum(1); f["n_meds_changed"] = med.isin(["Up", "Down"]).sum(1)
    f["emerg_plus_inpat"] = raw.number_emergency + raw.number_inpatient
    return f


H, E = history_features(raw), engineered(raw, X)
dx3 = raw.diag_1.astype(str).str.split(".").str[0].str[:3]


def target_enc(col, smooth=30):
    """out-of-fold-free: encode using TRAIN rows only (val/test just look up) with smoothing."""
    prior = y[tr].mean(); d = pd.DataFrame({"c": col.values[tr], "y": y[tr]}).groupby("c").y.agg(["sum", "count"])
    enc = (d["sum"] + prior * smooth) / (d["count"] + smooth)
    out = col.map(enc).fillna(prior).to_numpy(dtype=float).copy()
    # leave-one-out for train rows to avoid leakage
    s = d["sum"].reindex(col.values[tr]).values; n = d["count"].reindex(col.values[tr]).values
    out[tr] = (s - y[tr] + prior * smooth) / (n - 1 + smooth)
    return out


T = pd.DataFrame({"dx3_te": target_enc(dx3), "spec_te": target_enc(raw.medical_specialty.fillna("Unknown")),
                  "payer_te": target_enc(raw.payer_code.fillna("Unknown"))}, index=X.index)

sets = {"base": X, "+history": pd.concat([X, H], axis=1), "+engineered": pd.concat([X, E], axis=1), "+hist+eng": pd.concat([X, H, E], axis=1)}


def fit_xgb(Xd):
    m = XGBClassifier(n_estimators=494, max_depth=6, learning_rate=0.0257, subsample=0.909, colsample_bytree=0.64, min_child_weight=1,
                      reg_lambda=19, gamma=1.08, n_jobs=-1, random_state=42, eval_metric="logloss").fit(Xd.values[tr], y[tr]); return m


OUT = {"feature_sets": [], "model_families": []}
print(f"{'feature set':14s} val AUC   test AUC  test PR")
for k, Xd in sets.items():
    m = fit_xgb(Xd)
    pv, pt = m.predict_proba(Xd.values[va])[:, 1], m.predict_proba(Xd.values[te])[:, 1]
    print(f"{k:14s} {roc_auc_score(y[va], pv):.4f}   {roc_auc_score(y[te], pt):.4f}   {average_precision_score(y[te], pt):.4f}", flush=True)
    OUT["feature_sets"].append(dict(name=k, val_auc=float(roc_auc_score(y[va], pv)), test_auc=float(roc_auc_score(y[te], pt)), test_pr=float(average_precision_score(y[te], pt))))

Xa = sets["+history"]
print("\nmodel families on '+history' features")
res = {}
m = lgb.LGBMClassifier(n_estimators=600, learning_rate=0.02, num_leaves=31, min_child_samples=40, subsample=0.8, subsample_freq=1, colsample_bytree=0.6, reg_lambda=10, random_state=42, n_jobs=-1, verbose=-1).fit(Xa.values[tr], y[tr])
res["lightgbm"] = (m.predict_proba(Xa.values[va])[:, 1], m.predict_proba(Xa.values[te])[:, 1])
c = CatBoostClassifier(iterations=700, learning_rate=0.04, depth=6, l2_leaf_reg=8, random_seed=42, verbose=0, thread_count=-1).fit(Xa.values[tr], y[tr])
res["catboost"] = (c.predict_proba(Xa.values[va])[:, 1], c.predict_proba(Xa.values[te])[:, 1])
x = fit_xgb(Xa); res["xgboost"] = (x.predict_proba(Xa.values[va])[:, 1], x.predict_proba(Xa.values[te])[:, 1])
res["avg3"] = tuple(np.mean([res[k][i] for k in ("lightgbm", "catboost", "xgboost")], axis=0) for i in (0, 1))
for k, (pv, pt) in res.items():
    print(f"{k:10s} val {roc_auc_score(y[va], pv):.4f}  test {roc_auc_score(y[te], pt):.4f}  PR {average_precision_score(y[te], pt):.4f}", flush=True)
    OUT["model_families"].append(dict(name=k, val_auc=float(roc_auc_score(y[va], pv)), test_auc=float(roc_auc_score(y[te], pt)), test_pr=float(average_precision_score(y[te], pt))))

import json
json.dump(OUT, open(common.ROOT / "results" / "explore_v3.json", "w"), indent=1)
print("saved explore_v3.json")

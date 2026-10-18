"""Does performance hold up on LATER encounters? (time-ordered validation)

The data has no dates, but encounter_id grows with time. Patients are assigned to a period by the
encounter_id of their FIRST stay: earliest 70% of patients train, next 15% validate, latest 15% test.
No patient appears in two sets. Compared with the usual random patient split (same model, same size).
Output: results/temporal_check.json
"""
import json
import numpy as np
from sklearn.metrics import roc_auc_score, average_precision_score
from xgboost import XGBClassifier
import common

D = common.load()
raw, y, X = D["raw"], D["y"], D["XH"]
first = raw.groupby("patient_nbr").encounter_id.transform("min").values
order = np.argsort(np.unique(first)); cuts = np.quantile(first, [0.70, 0.85])
tr_t = np.where(first <= cuts[0])[0]; va_t = np.where((first > cuts[0]) & (first <= cuts[1]))[0]; te_t = np.where(first > cuts[1])[0]


def fit(tr):
    m = XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                      eval_metric="logloss", n_jobs=-1, random_state=common.SEED)
    return m.fit(X.values[tr], y[tr])


def report(m, te, thr):
    p = m.predict_proba(X.values[te])[:, 1]; yt = y[te]; f = p >= thr
    return dict(n=int(len(te)), base_rate=float(yt.mean()), roc_auc=float(roc_auc_score(yt, p)), pr_auc=float(average_precision_score(yt, p)),
                mean_predicted=float(p.mean()), flagged=float(f.mean()), recall=float(yt[f].sum() / yt.sum()), precision=float(yt[f].mean()) if f.any() else 0.0)


mt = fit(tr_t)
pv = mt.predict_proba(X.values[va_t])[:, 1]
thr = float(np.quantile(pv, 1 - 0.22))                # same follow-up load as the live model: top ~22% flagged
mr = fit(D["tr"])
out = dict(note="time-ordered by each patient's first encounter_id; random split = the project's patient-level split",
           threshold_top_share=0.22, threshold=thr,
           time_ordered=report(mt, te_t, thr), random_split=report(mr, D["te"], float(np.quantile(mr.predict_proba(X.values[D["va"]])[:, 1], 0.78))),
           train_period_base_rate=float(y[tr_t].mean()))
json.dump(out, open(common.ROOT / "results/temporal_check.json", "w"), indent=1)
print(json.dumps(out, indent=1))

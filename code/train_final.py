"""Train and save the final Phase I model: XGBoost (calibrated probabilities) + validation-tuned threshold.
Outputs to models/: readmission_xgb.joblib, model_card.json, model_card.md
"""
import json
from pathlib import Path
import numpy as np, joblib
from sklearn.metrics import roc_auc_score, average_precision_score, f1_score, recall_score, precision_score, brier_score_loss
import common

OUT = common.ROOT / "models"; OUT.mkdir(exist_ok=True)
D = common.load()
X, y = D["X"], D["y"]
model, p_te, p_va = common.train_predict(D, "XGB", "none")
yt, yv = y[D["te"]], y[D["va"]]
ts = np.linspace(0.02, 0.6, 117)
thr = float(ts[np.argmax([f1_score(yv, (p_va >= t).astype(int), zero_division=0) for t in ts])])
pred = (p_te >= thr).astype(int)
hi, mid = float(np.percentile(p_te, 80)), float(np.percentile(p_te, 50))
sg = common.subgroup_table(pred, yt, D["meta"].iloc[D["te"]].reset_index(drop=True))
card = dict(
    model="XGBoost, 300 trees, depth 4, lr 0.05, no rebalancing", data="UCI Diabetes 130-US Hospitals 1999-2008",
    target="readmitted in under 30 days", split=dict(train=len(D["tr"]), val=len(D["va"]), test=len(D["te"]), patient_overlap=0),
    n_features=X.shape[1], threshold=thr, threshold_rule="maximises F1 on validation set",
    risk_levels=dict(medium_from_score=mid, high_from_score=hi, rule="test-set percentiles: top 20% High, next 30% Medium"),
    test_metrics=dict(roc_auc=roc_auc_score(yt, p_te), pr_auc=average_precision_score(yt, p_te), brier=brier_score_loss(yt, p_te),
                      recall=recall_score(yt, pred), precision=precision_score(yt, pred, zero_division=0), f1=f1_score(yt, pred), flagged=float(pred.mean())),
    subgroups=sg.round(4).to_dict("records"),
    limitations=["1999-2008 data", "no clinical notes", "ROC-AUC about 0.67: weak individual-level signal", "fixed hyperparameters, one split/seed",
                 "research demonstration, not a clinical tool"])
joblib.dump(dict(model=model, columns=list(X.columns), threshold=thr, medium=mid, high=hi), OUT / "readmission_xgb.joblib")
json.dump(card, open(OUT / "model_card.json", "w"), indent=1, default=float)
m = card["test_metrics"]
md = f"""# Model card: readmission risk (Phase I)
- **Model:** {card['model']}; {card['n_features']} features; trained on {card['split']['train']:,} encounters (patient-level split, 0 overlap).
- **Operating threshold:** {thr:.2f} (max F1 on validation).
- **Test performance** (n={card['split']['test']:,}): ROC-AUC {m['roc_auc']:.3f}, PR-AUC {m['pr_auc']:.3f}, recall {m['recall']:.3f}, precision {m['precision']:.3f}, F1 {m['f1']:.3f}, flagged {m['flagged']:.1%}.
- **Subgroup error rates at threshold:**

| attribute | group | n | FNR | FPR | flag rate |
|---|---|---|---|---|---|
""" + "\n".join(f"| {r['attribute']} | {r['group']} | {r['n']} | {r['FNR']:.3f} | {r['FPR']:.3f} | {r['flag_rate']:.3f} |" for r in card["subgroups"]) + """

**Limitations:** 1999-2008 data; no notes; weak discrimination; fixed hyperparameters; research demonstration, not a clinical tool.
"""
open(OUT / "model_card.md", "w", encoding="utf8").write(md)
print(md)

"""Extra real data for the presentation -> results/deck_data.json"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import common
from service.scorer import Scorer
from sklearn.metrics import roc_curve, roc_auc_score

D = common.load(); raw, y, te = D["raw"], D["y"], D["te"]
out = {}

# readmission rate by number of prior inpatient stays and by age group (whole cohort)
b = pd.cut(raw.number_inpatient, [-1, 0, 1, 2, 100], labels=["0", "1", "2", "3+"])
out["by_prior"] = [dict(label=str(k), rate=float(y[(b == k).values].mean()), n=int((b == k).sum())) for k in ["0", "1", "2", "3+"]]
ag = D["meta"].age_group
out["by_age"] = [dict(label=k, rate=float(y[(ag == k).values].mean()), n=int((ag == k).sum())) for k in ["<50", "50-69", "70+"]]

# ROC curves on the held-out patient-level test set: Phase I XGBoost vs model v3
_, base_te, _ = common.train_predict(D, "XGB", "none")
S = Scorer()
v3_te = S.risk_from_matrix(D["XH"].iloc[te][S.columns])
grid = np.round(np.linspace(0, 1, 51), 2)
roc = {}
for name, p in [("phase1", base_te), ("v3", v3_te)]:
    f, t, _ = roc_curve(y[te], p)
    roc[name] = np.interp(grid, f, t).tolist(); roc[name + "_auc"] = float(roc_auc_score(y[te], p))
roc["fpr"] = grid.tolist()
out["roc"] = roc

# what each risk level meant on the held-out test patients (model v3)
lv = np.array([S.level(v) for v in v3_te])
out["levels"] = {k: dict(share=float((lv == k).mean()), rate=float(y[te][lv == k].mean()), n=int((lv == k).sum())) for k in ["High", "Medium", "Low"]}
out["overall_rate"] = float(y[te].mean())
json.dump(out, open(Path(__file__).resolve().parent.parent / "results" / "deck_data.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ["by_prior", "by_age", "levels", "overall_rate"]}, indent=0)[:900])
print("roc auc", roc["phase1_auc"], roc["v3_auc"])

"""Phase II system evaluation: failure cases, error profile, robustness, component ablation and compute cost.

Run after run_postacute.py: python code/postacute/evaluate_system.py  ->  results/postacute/system_eval.json
"""
import json
import os
import platform
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from xgboost import XGBClassifier

import common
from features import FACILITY, HOME, build

ROOT = common.ROOT


def main():
    art = joblib.load(ROOT / "models/postacute_model.joblib")
    cols, model, iso, thr = art["columns"], art["model"], art["iso"], art["thr"]
    data = common.load()
    raw = data["raw"]
    usable = raw.discharge_disposition_id.isin(FACILITY | HOME).to_numpy()
    X, _ = build(raw, cols, art["top_spec"])
    y = raw.discharge_disposition_id.isin(FACILITY).astype(int).to_numpy()
    tr, te = (np.intersect1d(data[k], np.where(usable)[0]) for k in ("tr", "te"))
    Xt, yt = X.iloc[te], y[te]
    p_raw = model.predict_proba(Xt[cols].values)[:, 1]
    p = iso.predict(p_raw)
    flag = p >= thr

    # ---- error profile
    def profile(mask):
        d = Xt[mask]
        return {"n": int(mask.sum()), "mean_age": float(d.age_num.mean()), "share_under_70": float((d.age_num < 70).mean()),
                "share_no_earlier_stay": float((d.prior_enc == 0).mean()), "share_medicare": float(d.get("payer_MC", pd.Series(0, index=d.index)).mean())}

    groups = {"found (true positive)": flag & (yt == 1), "missed (false negative)": ~flag & (yt == 1),
              "false alarm (false positive)": flag & (yt == 0), "correctly left (true negative)": ~flag & (yt == 0)}
    errors = {k: profile(v) for k, v in groups.items()}

    # ---- one representative case of each kind (median score inside its group, so not hand-picked)
    expl = shap.TreeExplainer(model)
    from app import plain, ARTEFACT_FILTER
    cases = []
    for name, mask in groups.items():
        idx = np.where(mask)[0]
        i = idx[np.argsort(p[idx])[len(idx) // 2]]
        sv = expl.shap_values(Xt.iloc[[i]][cols].values)[0]
        top = sorted(range(len(cols)), key=lambda j: -abs(sv[j]))
        reasons = [{"text": plain(cols[j], Xt.iloc[i][cols[j]]), "effect": float(sv[j])} for j in top if ARTEFACT_FILTER(cols[j], Xt.iloc[i][cols[j]])][:4]
        cases.append({"kind": name, "risk": float(p[i]), "needed_facility": bool(yt[i]), "flagged": bool(flag[i]),
                      "age": raw.age.iloc[te[i]].strip("[)"), "reasons": reasons})

    # ---- robustness: information missing or wrong at admission
    def auc_with(frame):
        return float(roc_auc_score(yt, iso.predict(model.predict_proba(frame[cols].values)[:, 1])))

    def blank(prefixes):
        f = Xt.copy()
        f[[c for c in cols if c.startswith(prefixes)]] = 0.0
        return f

    def no_history():
        f = Xt.copy()
        for c in ("number_inpatient", "number_emergency", "number_outpatient", "prior_enc", "prior_long"):
            if c in f:
                f[c] = 0.0
        f["prior_los_mean"] = -1.0
        return f

    rng = np.random.default_rng(42)
    noisy = Xt.copy()
    noisy["age_num"] = noisy.age_num + rng.choice([-10, 0, 10], len(noisy))
    robustness = [{"condition": "All information present", "roc_auc": auc_with(Xt)},
                  {"condition": "Insurance not recorded", "roc_auc": auc_with(blank("payer_"))},
                  {"condition": "Diagnosis and specialty not yet known", "roc_auc": auc_with(blank(("diag_", "spec_")))},
                  {"condition": "No history available (new patient)", "roc_auc": auc_with(no_history())},
                  {"condition": "Age wrong by up to 10 years", "roc_auc": auc_with(noisy)}]

    # ---- component ablation and cost, same data and split
    def timed(m):
        t = time.perf_counter()
        m.fit(X.iloc[tr][cols].values, y[tr])
        fit = time.perf_counter() - t
        t = time.perf_counter()
        pp = m.predict_proba(Xt[cols].values)[:, 1]
        return {"train_seconds": round(fit, 2), "test_seconds": round(time.perf_counter() - t, 3), "roc_auc": float(roc_auc_score(yt, pp))}

    cost = {"Logistic regression": timed(LogisticRegression(max_iter=2000)),
            "Random forest": timed(RandomForestClassifier(n_estimators=300, min_samples_leaf=10, random_state=42, n_jobs=-1)),
            "XGBoost": timed(XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=42, n_jobs=-1))}

    one = Xt.iloc[[0]][cols].values
    iso.predict(model.predict_proba(one)[:, 1]), expl.shap_values(one)   # warm up
    lat = []
    for _ in range(200):
        t = time.perf_counter()
        iso.predict(model.predict_proba(one)[:, 1])
        expl.shap_values(one)
        lat.append((time.perf_counter() - t) * 1000)
    t = time.perf_counter()
    iso.predict(model.predict_proba(Xt.iloc[:300][cols].values)[:, 1]), expl.shap_values(Xt.iloc[:300][cols].values)
    resources = {"machine": f"{platform.system()} {platform.release()}, {os.cpu_count()} logical CPU cores, no GPU used",
                 "python": platform.python_version(), "one_patient_ms_median": round(float(np.median(lat)), 1),
                 "one_patient_ms_p95": round(float(np.percentile(lat, 95)), 1), "batch_300_seconds": round(time.perf_counter() - t, 2),
                 "model_file_mb": round((ROOT / "models/postacute_model.joblib").stat().st_size / 1e6, 2), "api_cost": 0}

    ablation = [{"component": "Full system (XGBoost + calibration)", "roc_auc": float(roc_auc_score(yt, p)), "brier": float(brier_score_loss(yt, p))},
                {"component": "Without calibration", "roc_auc": float(roc_auc_score(yt, p_raw)), "brier": float(brier_score_loss(yt, p_raw))},
                {"component": "Without the model (age only)", "roc_auc": float(roc_auc_score(yt, Xt.age_num)), "brier": None}]

    # retrained without race, to see what the model loses if race is removed as an input
    nr = [c for c in cols if not c.startswith("race_")]
    m2 = XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=42, n_jobs=-1).fit(X.iloc[tr][nr].values, y[tr])
    pr = m2.predict_proba(Xt[nr].values)[:, 1]
    ablation.insert(2, {"component": "Retrained without race as an input", "roc_auc": float(roc_auc_score(yt, pr)), "brier": float(brier_score_loss(yt, pr))})

    out = {"n_test": int(len(yt)), "threshold": float(thr), "errors": errors, "cases": cases, "robustness": robustness,
           "ablation": ablation, "cost": cost, "resources": resources}
    (ROOT / "results/postacute/system_eval.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

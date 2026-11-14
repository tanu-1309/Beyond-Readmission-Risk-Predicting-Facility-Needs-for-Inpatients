"""Recent-data check on New York SPARCS public discharge records (2021-2023).

Same question as the main study, on diabetes-principal-diagnosis adult admissions:
train on 2021, calibrate on 2022, test on 2023 (a true temporal split). Also tests how a
model trained on the 1999-2008 UCI data holds up on 2023, using only the shared fields.
Source: health.data.ny.gov, datasets tg3i-cinn (2021), 5dtw-tffi (2022), 46xm-urtu (2023).
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, precision_recall_curve, roc_auc_score
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/external/ny_sparcs"
OUT = ROOT / "results/postacute"
SEED = 42

FACILITY = {"Skilled Nursing Home", "Inpatient Rehabilitation Facility", "Medicare Cert Long Term Care Hospital",
            "Medicaid Cert Nursing Facility", "Facility w/ Custodial/Supportive Care",
            "Hosp Basd Medicare Approved Swing Bed", "Short-term Hospital"}
HOME = {"Home or Self Care", "Home w/ Home Health Services"}
# fields known when the patient arrives (length of stay and anything coded at discharge are left out)
FIELDS = ["age_group", "gender", "race", "ethnicity", "type_of_admission", "emergency_department_indicator",
          "payment_typology_1", "hospital_service_area"]
AGES = ["18 to 29", "30 to 49", "50 to 69", "70 or Older"]


def load(year):
    d = pd.read_csv(DATA / f"diabetes_{year}.csv", dtype=str)
    d = d[d.age_group.isin(AGES) & d.patient_disposition.isin(FACILITY | HOME)].reset_index(drop=True)
    d[FIELDS] = d[FIELDS].fillna("Unknown")
    return d, d.patient_disposition.isin(FACILITY).astype(int).to_numpy()


def encode(d, columns=None):
    x = pd.get_dummies(d[FIELDS].drop(columns="age_group"), dtype=float)
    x.insert(0, "age_rank", d.age_group.map({a: i for i, a in enumerate(AGES)}).astype(float))
    x.columns = [c.replace("[", "(").replace("]", ")").replace("<", "under ") for c in x.columns]
    return x if columns is None else x.reindex(columns=columns, fill_value=0.0)


def metrics(y, p):
    return {"roc_auc": roc_auc_score(y, p), "pr_auc": average_precision_score(y, p), "brier": brier_score_loss(y, p)}


def caught_at(y, p, share, seed=SEED):
    """Share of facility patients found when planning for the top `share` of admissions (random tie-breaks)."""
    order = np.lexsort((np.random.default_rng(seed).random(len(p)), -np.asarray(p)))
    n = int(round(share * len(y)))
    return float(y[order[:n]].sum() / y.sum())


def xgb():
    return XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                         eval_metric="logloss", random_state=SEED, n_jobs=-1)


def shared_uci(d):
    """UCI (1999-2008) and NY rows mapped to the same few admission-time fields."""
    return pd.DataFrame({
        "age_rank": d["age"].astype(float),
        "female": (d["gender"] == "F").astype(float),
        "white": (d["race"] == "W").astype(float),
        "black": (d["race"] == "B").astype(float),
        "emergency": (d["adm"] == "Emergency").astype(float),
        "elective": (d["adm"] == "Elective").astype(float),
        "medicare": (d["pay"] == "Medicare").astype(float),
        "medicaid": (d["pay"] == "Medicaid").astype(float),
        "selfpay": (d["pay"] == "Self-Pay").astype(float),
    })


def uci_rows():
    sys.path.insert(0, str(ROOT / "code"))
    sys.path.insert(0, str(ROOT / "code/postacute"))
    import common
    import features as F
    raw = pd.read_csv(common.DATA / "diabetic_data.csv" if hasattr(common, "DATA") else ROOT / "data/raw/diabetic_data.csv", na_values="?")
    raw = raw[raw.discharge_disposition_id.isin(set(F.FACILITY) | set(F.HOME))]
    low = raw.age.str.extract(r"\[(\d+)-")[0].astype(int)
    raw, low = raw[low >= 20], low[low >= 20]
    d = pd.DataFrame({
        "age": np.select([low < 30, low < 50, low < 70], [0, 1, 2], 3),
        "gender": raw.gender.map({"Female": "F", "Male": "M"}),
        "race": raw.race.map({"Caucasian": "W", "AfricanAmerican": "B"}),
        "adm": raw.admission_type_id.map({1: "Emergency", 2: "Urgent", 3: "Elective"}),
        "pay": raw.payer_code.map({"MC": "Medicare", "MD": "Medicaid", "SP": "Self-Pay"}),
    })
    return shared_uci(d), raw.discharge_disposition_id.isin(set(F.FACILITY)).astype(int).to_numpy()


def ny_shared(d):
    return shared_uci(pd.DataFrame({
        "age": d.age_group.map({a: i for i, a in enumerate(AGES)}),
        "gender": d.gender,
        "race": d.race.map({"White": "W", "Black/African American": "B"}),
        "adm": d.type_of_admission,
        "pay": d.payment_typology_1,
    }))


def main():
    (tr, ytr), (va, yva), (te, yte) = load(2021), load(2022), load(2023)
    xtr = encode(tr)
    cols = list(xtr.columns)
    xva, xte = encode(va, cols), encode(te, cols)

    models = {"LR": LogisticRegression(max_iter=2000),
              "RF": RandomForestClassifier(n_estimators=300, min_samples_leaf=50, random_state=SEED, n_jobs=-1),
              "XGB": xgb()}
    res, preds = {}, {}
    for name, m in models.items():
        m.fit(xtr, ytr)
        preds[name] = m.predict_proba(xte)[:, 1]
        res[name] = metrics(yte, preds[name])
        print(name, {k: round(v, 3) for k, v in res[name].items()})

    model = models["XGB"]
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0.001, y_max=0.999).fit(model.predict_proba(xva)[:, 1], yva)
    p = iso.predict(preds["XGB"])
    pv = iso.predict(model.predict_proba(xva)[:, 1])
    pr, rc, th = precision_recall_curve(yva, pv)
    thr = float(th[np.argmax(2 * pr[:-1] * rc[:-1] / np.clip(pr[:-1] + rc[:-1], 1e-9, None))])

    rng = np.random.default_rng(SEED)
    boots = []
    for _ in range(200):
        i = rng.integers(0, len(yte), len(yte))
        boots.append(roc_auc_score(yte[i], p[i]))

    age = xte.age_rank.to_numpy()
    shares = [0.1, 0.2, 0.3]
    workload = [{"share": s, "model": caught_at(yte, p, s), "age": caught_at(yte, age, s), "random": s} for s in shares]

    groups = {"age": te.age_group, "gender": te.gender, "race": te.race, "ethnicity": te.ethnicity}
    sub = []
    for attr, col in groups.items():
        for g in sorted(col.unique()):
            m = (col == g).to_numpy()
            if m.sum() >= 50 and yte[m].sum() >= 20:
                sub.append({"attribute": attr, "group": g, "n": int(m.sum()), "observed": float(yte[m].mean()),
                            "flagged": float((p[m] >= thr).mean()), "recall": float((p[m][yte[m] == 1] >= thr).mean())})

    deciles = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False)
    cal = [{"pred": float(p[deciles == k].mean()), "obs": float(yte[deciles == k].mean())} for k in range(10)]

    # old model on new patients: same few fields, trained on 1999-2008, scored on 2023
    xu, yu = uci_rows()
    old = xgb().fit(xu, yu)
    new = xgb().fit(ny_shared(tr), ytr)
    p_old, p_new = old.predict_proba(ny_shared(te))[:, 1], new.predict_proba(ny_shared(te))[:, 1]
    transfer = {"old_1999_2008": metrics(yte, p_old), "new_2021": metrics(yte, p_new),
                "old_mean_predicted": float(p_old.mean()), "new_mean_predicted": float(p_new.mean()),
                "actual_rate": float(yte.mean()), "uci_rows": int(len(yu)), "fields": list(xu.columns)}

    out = {"source": "New York SPARCS de-identified inpatient discharges, 2021-2023 (health.data.ny.gov)",
           "cohort": "Adults admitted with diabetes as principal diagnosis, discharged home or to a facility",
           "n": {"train_2021": len(ytr), "calibrate_2022": len(yva), "test_2023": len(yte)},
           "prevalence": {"train_2021": float(ytr.mean()), "calibrate_2022": float(yva.mean()), "test_2023": float(yte.mean())},
           "models": res, "final": dict(metrics(yte, p), auc_ci=[float(np.quantile(boots, 0.025)), float(np.quantile(boots, 0.975))], threshold=thr),
           "age_auc": float(roc_auc_score(yte, age)), "workload": workload, "subgroups": sub, "calibration": cal, "transfer": transfer}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ny_results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    joblib.dump({"model": model, "iso": iso, "columns": cols, "base_rate": float(yte.mean()),
                 "options": {f: sorted(tr[f].unique().tolist()) for f in FIELDS}}, ROOT / "models/ny_model.joblib")
    print(json.dumps({k: out[k] for k in ("n", "prevalence", "final", "age_auc", "workload", "transfer")}, indent=1))
    for s in sub:
        print(s["attribute"], s["group"], s["n"], round(s["observed"], 3), round(s["flagged"], 3), round(s["recall"], 3))


if __name__ == "__main__":
    main()

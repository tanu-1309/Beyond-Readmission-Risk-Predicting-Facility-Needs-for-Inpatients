"""Production scoring: validate raw encounter records -> features -> calibrated risk + explanation + drift check."""
import re
from pathlib import Path
import numpy as np, pandas as pd, joblib, shap

ROOT = Path(__file__).resolve().parents[2]
sys_path = str(ROOT / "code")
import sys
if sys_path not in sys.path: sys.path.insert(0, sys_path)
import common

AGE_BRACKETS = [f"[{a}-{a+10})" for a in range(0, 100, 10)]
REQUIRED_NUM = {"time_in_hospital": (1, 14), "num_lab_procedures": (0, 150), "num_procedures": (0, 6), "num_medications": (0, 100),
                "number_outpatient": (0, 50), "number_emergency": (0, 80), "number_inpatient": (0, 30), "number_diagnoses": (1, 16)}
REQUIRED_CAT = {"age": AGE_BRACKETS, "gender": ["Male", "Female", "Unknown/Invalid"]}
HISTORY = {"prior_enc": (0, 200), "prior_bounce": (0, 200), "prev_was_bounce": (0, 1), "prior_los_sum": (0, 5000)}
REQUIRED_ID = ["admission_type_id", "discharge_disposition_id", "admission_source_id"]
OPTIONAL_DEFAULTS = {"race": None, "diag_1": None, "payer_code": None, "medical_specialty": None, "diag_2": None, "diag_3": None,
                     "max_glu_serum": "None", **{k: 0 for k in HISTORY}, "A1Cresult": "None", "change": "No", "diabetesMed": "No", **{m: "No" for m in common.MED_COLS}}
MED_VALUES = ["No", "Steady", "Up", "Down"]
EXCLUDED_DISPOSITIONS = {"11", "13", "14", "19", "20", "21"}


def pretty(feature):
    f = feature.replace("_", " ")
    return re.sub(r"\s+", " ", f).strip()


class ValidationError(Exception):
    def __init__(self, errors): self.errors = errors; super().__init__("; ".join(errors))


class Scorer:
    def __init__(self, path=None):
        v3 = ROOT / "models" / "readmission_v3.joblib"
        self.art = joblib.load(path or (v3 if v3.exists() else ROOT / "models" / "readmission_v2.joblib"))
        a = self.art
        self.version, self.columns = a["version"], a["columns"]
        self.thr_cost, self.thr_f1, self.levels = a["thr_cost"], a["thr_f1"], a["levels"]
        self.explainer = shap.TreeExplainer(a["xgb"])

    # ---------- validation / preprocessing
    def validate(self, rec):
        errs = []
        for k, (lo, hi) in REQUIRED_NUM.items():
            if k not in rec or rec[k] in (None, ""): errs.append(f"{k} is required"); continue
            try: v = float(rec[k])
            except (TypeError, ValueError): errs.append(f"{k} must be a number"); continue
            if not (lo <= v <= hi): errs.append(f"{k}={v:g} outside plausible range {lo}-{hi}")
        for k, allowed in REQUIRED_CAT.items():
            if rec.get(k) not in allowed: errs.append(f"{k} must be one of {allowed}")
        for k, (lo, hi) in HISTORY.items():
            if k in rec and rec[k] not in (None, ""):
                try: v = float(rec[k])
                except (TypeError, ValueError): errs.append(f"{k} must be a number"); continue
                if not (lo <= v <= hi): errs.append(f"{k}={v:g} outside plausible range {lo}-{hi}")
        for k in REQUIRED_ID:
            if rec.get(k) in (None, ""): errs.append(f"{k} is required")
        if str(rec.get("discharge_disposition_id")) in EXCLUDED_DISPOSITIONS:
            errs.append("discharge_disposition indicates death or hospice: outside the intended population")
        for m in common.MED_COLS:
            if m in rec and rec[m] not in MED_VALUES: errs.append(f"{m} must be one of {MED_VALUES}")
        return errs

    def to_frame(self, records):
        rows, errors = [], {}
        for i, r in enumerate(records):
            e = self.validate(r)
            if e: errors[i] = e
            row = {**OPTIONAL_DEFAULTS, **{k: v for k, v in r.items() if v not in (None, "")}}
            for k in ("race", "payer_code", "medical_specialty", "diag_1", "diag_2", "diag_3"):
                row.setdefault(k, np.nan)
            rows.append(row)
        if errors: raise ValidationError([f"record {i}: {m}" for i, ms in errors.items() for m in ms])
        df = pd.DataFrame(rows)
        for c in list(REQUIRED_NUM) + list(HISTORY): df[c] = df[c].astype(float)
        for c in ("diag_1", "diag_2", "diag_3"): df[c] = df[c].where(df[c].notna(), np.nan)
        return df

    def featurize(self, records):
        df = self.to_frame(records)
        X, aux, _ = common.featurize(df, self.art["top_specialties"], self.columns)
        return X

    # ---------- scoring
    def risk_from_matrix(self, X):
        a = self.art
        if "members" in a:                                  # v3: average of XGBoost, LightGBM, CatBoost
            return a["iso"].predict(np.mean([m.predict_proba(X.values)[:, 1] for m in a["members"]], axis=0))
        px = a["xgb"].predict_proba(X.values)[:, 1]
        pl = a["lr"].predict_proba(a["scaler"].transform(X.values))[:, 1]
        return a["iso"].predict(a["w"] * px + (1 - a["w"]) * pl)

    def level(self, p):
        return "High" if p >= self.thr_cost else ("Medium" if p >= self.levels["medium"] else "Low")

    def explain(self, X, k=5):
        sv = self.explainer.shap_values(X.values)
        out = []
        for i in range(len(X)):
            s = pd.Series(sv[i], index=X.columns)
            top = s.reindex(s.abs().sort_values(ascending=False).index)[:k]
            out.append([dict(key=f, feature=pretty(f), value=float(X.iloc[i][f]), effect=float(v), direction="raises risk" if v > 0 else "lowers risk") for f, v in top.items()])
        return out

    def score_matrix(self, X, explain=True, k=5):
        p = self.risk_from_matrix(X)
        ex = self.explain(X, k) if explain else [None] * len(X)
        return [dict(risk=float(pi), level=self.level(pi), flag=bool(pi >= self.thr_cost), factors=e) for pi, e in zip(p, ex)]

    def score(self, records, explain=True, k=5):
        X = self.featurize(records)
        return self.score_matrix(X, explain, k), X

    # ---------- drift (population stability index vs. training distribution)
    def drift(self, X):
        out = {}
        for c, ref in self.art["drift_ref"].items():
            if c not in X: continue
            e = np.clip(np.array(ref["props"]), 1e-4, None)
            a = np.clip(np.histogram(X[c], ref["edges"])[0] / max(len(X), 1), 1e-4, None)
            psi = float(((a - e) * np.log(a / e)).sum())
            out[c] = dict(psi=psi, status="ok" if psi < 0.1 else ("watch" if psi < 0.25 else "alert"))
        return out

    def info(self):
        a = self.art
        return dict(version=a["version"], trained_at=a["trained_at"], threshold_cost=a["thr_cost"], threshold_f1=a["thr_f1"], cost_ratio=a["cost_ratio"],
                    levels=a["levels"], ensemble=("xgboost+lightgbm+catboost average" if "members" in a else f"xgboost weight {a['w']}"), n_features=len(a["columns"]), base_rate=a["base_rate"], test_metrics=a["metrics"],
                    intended_use="Research demonstration: rank discharges by 30-day readmission risk to prioritise follow-up. Not a clinical decision tool.")

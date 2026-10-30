"""Admission-time features for predicting whether the patient will need post-acute care (a facility) instead of going home.

RULE: only information that exists when the patient is admitted. Deliberately EXCLUDED because they are only known
during or after the stay: num_lab_procedures, num_procedures, num_medications, number_diagnoses, medication columns,
A1C / glucose results, discharge disposition, readmission label, time_in_hospital itself.
Allowed history comes only from the same patient's EARLIER encounters (ordered by encounter_id).
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common

LONG_DAYS = 7
SOURCE = {1: "Physician referral", 2: "Clinic referral", 3: "HMO referral", 4: "Transfer from hospital", 5: "Transfer from facility", 6: "Transfer other",
          7: "Emergency room", 8: "Court/law", 9: "Not available", 17: "Not mapped", 20: "Not mapped", 22: "Transfer inpatient", 25: "Ambulatory surgery"}
TYPE = {1: "Emergency", 2: "Urgent", 3: "Elective", 4: "Newborn", 5: "Not available", 6: "Not available", 7: "Trauma centre", 8: "Not mapped"}
GROUPS = {  # which feature block each column prefix belongs to (for the ablation)
    "basic": ["age_num", "gender_", "race_", "admission_type_", "admission_source_", "payer_"],
    "utilization": ["number_outpatient", "number_emergency", "number_inpatient", "prior_enc", "prior_los_mean", "prior_long"],
    "clinical": ["diag_", "spec_"]}


def history(raw):
    """Earlier-stay history per encounter, using only that patient's previous encounters."""
    r = raw[["patient_nbr", "encounter_id", "time_in_hospital"]].copy()
    r["_i"] = np.arange(len(r)); r = r.sort_values(["patient_nbr", "encounter_id"])
    g = r.groupby("patient_nbr")
    r["prior_enc"] = g.cumcount()
    prev = g.time_in_hospital.shift(1)
    r["prior_los_mean"] = (g.time_in_hospital.cumsum() - r.time_in_hospital) / r.prior_enc.replace(0, np.nan)
    r["prior_long"] = ((r.time_in_hospital >= LONG_DAYS).astype(int).groupby(r.patient_nbr).cumsum() - (r.time_in_hospital >= LONG_DAYS).astype(int))
    r["prior_los_mean"] = r.prior_los_mean.fillna(-1)
    return r.sort_values("_i")[["prior_enc", "prior_los_mean", "prior_long"]].reset_index(drop=True)


def build(raw, columns=None, top_spec=None):
    d = pd.DataFrame(index=raw.index)
    d["age_num"] = raw.age.str.extract(r"\[(\d+)-")[0].astype(float) + 5
    for c in ("number_outpatient", "number_emergency", "number_inpatient"): d[c] = raw[c].astype(float)
    d = pd.concat([d, history(raw)], axis=1)
    top_spec = top_spec or raw.medical_specialty.value_counts().head(10).index.tolist()
    cats = {"gender": raw.gender.fillna("Unknown"), "race": raw.race.fillna("Unknown"),
            "admission_type": raw.admission_type_id.map(TYPE).fillna("Not mapped"), "admission_source": raw.admission_source_id.map(SOURCE).fillna("Other"),
            "payer": raw.payer_code.fillna("Unknown"), "spec": raw.medical_specialty.where(raw.medical_specialty.isin(top_spec), "Other").where(raw.medical_specialty.notna(), "Unknown"),
            "diag": raw.diag_1.map(common._icd)}
    X = pd.concat([d, pd.get_dummies(pd.DataFrame(cats), dtype=float)], axis=1)
    if columns is not None: X = X.reindex(columns=columns, fill_value=0.0)
    return X, top_spec


def block_columns(cols, blocks):
    pre = [p for b in blocks for p in GROUPS[b]]
    return [c for c in cols if any(c.startswith(p) for p in pre)]

FACILITY = {2, 3, 4, 5, 22, 23, 24, 27, 28, 29, 30}   # discharged to a facility
HOME = {1, 6, 8}                                        # home, or home with health service

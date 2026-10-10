"""Clinician-facing rules: per-patient attention flags and batch-level alerts (plain language, rule-based, separate from the model)."""

FACT_KEYS = ["number_inpatient", "number_emergency", "number_outpatient", "time_in_hospital", "num_medications", "number_diagnoses",
             "discharge_disposition_id", "prior_enc", "prior_bounce", "prev_was_bounce", "A1Cresult", "insulin", "diabetesMed", "diag_1"]


def _num(rec, k):
    try: return float(rec.get(k) or 0)
    except (TypeError, ValueError): return 0.0


def patient_flags(rec):
    """Attention flags taken straight from the record (not from the model)."""
    out = []
    if _num(rec, "prev_was_bounce") >= 1 or _num(rec, "prior_bounce") >= 1:
        out.append(dict(code="bounce", severity="high", label="Returned within 30 days before"))
    if _num(rec, "number_inpatient") >= 3:
        out.append(dict(code="frequent", severity="high", label=f"{int(_num(rec, 'number_inpatient'))} inpatient stays in the past year"))
    if _num(rec, "number_emergency") >= 3:
        out.append(dict(code="emergency", severity="medium", label=f"{int(_num(rec, 'number_emergency'))} emergency visits in the past year"))
    if _num(rec, "num_medications") >= 20:
        out.append(dict(code="meds", severity="medium", label=f"Complex regimen: {int(_num(rec, 'num_medications'))} medications"))
    if str(rec.get("A1Cresult")) == ">8":
        out.append(dict(code="a1c", severity="medium", label="HbA1c above 8"))
    if _num(rec, "time_in_hospital") >= 8:
        out.append(dict(code="longstay", severity="medium", label=f"Long stay: {int(_num(rec, 'time_in_hospital'))} days"))
    return out


def plain_problem(p):
    """Turn a validator message into plain words for the worklist screen."""
    import re
    p = re.sub(r"must be one of \[.*?\]|must be one of \{.*?\}|must be one of \(.*?\)", "has a value we do not recognise", p)
    p = p.replace(" is required", " is missing").replace("_", " ")
    return p


def build_alerts(rows, n_rejected, rejected, drift):
    """Batch-level alerts, most urgent first. 'filter' tells the UI which patients to show."""
    A = []
    n_high = sum(r["level"] == "High" for r in rows)
    if n_high:
        A.append(dict(id="high", severity="critical", count=n_high, filter="High", title=f"{n_high} patient{'s' if n_high != 1 else ''} recommended for follow-up before discharge",
                      detail="Highest estimated chance of returning within 30 days. Consider a call within 48 hours, a medication review and an early clinic visit."))
    n_bounce = sum(any(f["code"] == "bounce" for f in r["flags"]) for r in rows)
    if n_bounce:
        A.append(dict(id="bounce", severity="warning", count=n_bounce, filter="bounce", title=f"{n_bounce} patient{'s' if n_bounce != 1 else ''} came back within 30 days before",
                      detail="A previous bounce-back is one of the strongest warning signs in the record."))
    n_freq = sum(any(f["code"] == "frequent" for f in r["flags"]) for r in rows)
    if n_freq:
        A.append(dict(id="frequent", severity="warning", count=n_freq, filter="frequent", title=f"{n_freq} patient{'s' if n_freq != 1 else ''} with 3 or more inpatient stays in the past year",
                      detail="Frequent admissions are the single biggest driver of the risk score."))
    if n_rejected:
        why = [f"row {r['row'] + 1}: {plain_problem(r['problems'][0])}" for r in rejected[:3]]
        A.append(dict(id="rejected", severity="warning", count=n_rejected, filter=None, title=f"{n_rejected} record{'s' if n_rejected != 1 else ''} could not be scored",
                      detail="These rows have a missing or invalid value, so those patients are NOT on the list and need a manual check. Examples: " + "; ".join(why)))
    if drift:
        bad = [k for k, d in drift.items() if d["status"] == "alert"]
        watch = [k for k, d in drift.items() if d["status"] == "watch"]
        if bad or watch:
            names = ", ".join(k.replace("_", " ") for k in (bad or watch))
            A.append(dict(id="drift", severity="warning" if bad else "info", count=len(bad or watch), filter=None,
                          title="This batch looks different from the data the model learned from" if bad else "Small differences from the data the model learned from",
                          detail=f"Check: {names}. Scores may be less reliable until this is understood."))
    A.append(dict(id="caution", severity="info", count=None, filter=None, title="Use as a guide, not a decision",
                  detail="The model is moderately accurate. Most patients it flags do not come back, and some it does not flag do. Clinical judgment comes first."))
    return A

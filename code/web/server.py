"""Flask backend for the Phase I evaluation interface.  Run:  python code/web/server.py"""
import json, sys, threading
from pathlib import Path
import numpy as np, pandas as pd
from flask import Flask, jsonify, request, send_from_directory
from sklearn.metrics import (roc_auc_score, average_precision_score, roc_curve, precision_recall_curve,
                             confusion_matrix, brier_score_loss, f1_score, precision_score, recall_score)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common
import shap

RES = common.ROOT / "results"
app = Flask(__name__, static_folder="static", static_url_path="/static")

D = common.load()
X = D["XH"]          # 207 base features + 4 patient-history features (model v3)
META_TE = D["meta"].iloc[D["te"]].reset_index(drop=True)
YT, YV = D["y"][D["te"]], D["y"][D["va"]]
_runs, _lock = {}, threading.Lock()


def run(model, strategy):
    key = (model, strategy)
    with _lock:
        if key not in _runs:
            _runs[key] = common.train_predict(D, model, strategy)
        return _runs[key]


def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)): return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.integer): return int(o)
    return o


def J(o): return jsonify(clean(o))


def thin(a, n=150):
    if len(a) <= n: return list(range(len(a)))
    return sorted(set(np.linspace(0, len(a) - 1, n).astype(int).tolist()))


@app.route("/")
def index(): return send_from_directory(app.static_folder, "index.html")


@app.route("/api/overview")
def overview():
    A = json.load(open(RES / "expA_reproduction.json"))
    return J(dict(cohort=A["cohort"], split=A["split"]))


@app.route("/api/reproduction")
def reproduction():
    A = json.load(open(RES / "expA_reproduction.json"))
    return J(dict(repro=A["repro"], meta=A["meta"]))


@app.route("/api/comparison")
def comparison():
    A = json.load(open(RES / "expA_reproduction.json"))
    shp = pd.read_csv(RES / "shap_top15.csv")
    shp.columns = ["feature", "value"]
    return J(dict(models={m: v["patient_split"] for m, v in A["repro"].items()}, shap=shp.to_dict("records")))


@app.route("/api/extension")
def extension():
    return J(pd.read_csv(RES / "expB_imbalance.csv").to_dict("records"))


@app.route("/api/fairness")
def fairness():
    return J(pd.read_csv(RES / "expB_fairness_levels.csv").to_dict("records"))


@app.route("/api/evaluate", methods=["POST"])
def evaluate():
    b = request.get_json(force=True)
    model, strat = b.get("model", "XGB"), b.get("strategy", "none")
    if model not in ("LR", "RF", "XGB", "MLP") or strat not in ("none", "class_weight", "SMOTE"):
        return J({"error": "bad model or strategy"}), 400
    _, p_te, p_va = run(model, strat)
    ts = np.linspace(0.02, 0.9, 89)
    best = float(ts[np.argmax([f1_score(YV, (p_va >= t).astype(int), zero_division=0) for t in ts])])
    thr = float(b.get("threshold", 0.5))
    pred = (p_te >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(YT, pred, labels=[0, 1]).ravel()
    fpr, tpr, _ = roc_curve(YT, p_te); i = thin(fpr)
    pr, rc, _ = precision_recall_curve(YT, p_te); j = thin(pr)
    cal = pd.DataFrame({"p": p_te, "y": YT, "b": pd.qcut(p_te, 10, duplicates="drop")}).groupby("b", observed=True).agg(pred=("p", "mean"), obs=("y", "mean")).reset_index(drop=True)
    sg = common.subgroup_table(pred, YT, META_TE)
    return J(dict(
        best_threshold=best, threshold=thr,
        metrics=dict(roc_auc=roc_auc_score(YT, p_te), pr_auc=average_precision_score(YT, p_te), recall=recall_score(YT, pred),
                     precision=precision_score(YT, pred, zero_division=0), f1=f1_score(YT, pred, zero_division=0),
                     brier=brier_score_loss(YT, p_te), flagged=float(pred.mean()), accuracy=float((pred == YT).mean())),
        confusion=dict(tn=int(tn), fp=int(fp), fn=int(fn), tp=int(tp)),
        roc=dict(x=fpr[i].tolist(), y=tpr[i].tolist()), pr=dict(x=rc[j].tolist(), y=pr[j].tolist(), base=float(YT.mean())),
        calibration=dict(x=cal.pred.tolist(), y=cal.obs.tolist()),
        subgroups=sg.to_dict("records"), n_test=int(len(YT))))


# ---------------- risk calculator ----------------
NUMERIC = {"age_num": "Age (years)", "time_in_hospital": "Days in hospital", "num_lab_procedures": "Lab procedures",
           "num_procedures": "Procedures", "num_medications": "Number of medications", "number_outpatient": "Prior outpatient visits",
           "number_emergency": "Prior emergency visits", "number_inpatient": "Prior inpatient visits", "number_diagnoses": "Number of diagnoses",
           "prior_enc": "Earlier admissions on record", "prior_bounce": "Earlier 30-day returns"}
CATEG = {"gender": "Gender", "discharge_disposition_id": "Discharge disposition", "diag_1": "Primary diagnosis group",
         "A1Cresult": "HbA1c result", "insulin": "Insulin", "change": "Medication change", "diabetesMed": "Diabetes medication"}


def options_for(prefix):
    return [c[len(prefix) + 1:] for c in X.columns if c.startswith(prefix + "_")]


DISPO = {"1": "Home", "2": "Short-term hospital", "3": "Skilled nursing facility", "4": "Intermediate care", "5": "Other inpatient",
         "6": "Home with health service", "7": "Left against advice", "8": "Home IV provider", "9": "Admitted as inpatient here", "10": "Neonate transfer",
         "12": "Still a patient", "15": "Swing bed", "16": "Outpatient transfer", "17": "Other outpatient", "18": "Not recorded", "22": "Rehab facility",
         "23": "Long-term care", "24": "Nursing facility (Medicaid)", "25": "Not recorded", "27": "Federal facility", "28": "Psychiatric hospital"}
CAT_LABELS = {"A1Cresult": {"None": "Not measured", ">7": "Above 7 (up to 8)", ">8": "Above 8", "Norm": "Normal"},
              "change": {"Ch": "Medication changed", "No": "No change"}, "diag_1": {"Missing": "Not recorded"},
              "insulin": {"No": "Not on insulin", "Steady": "Steady dose", "Up": "Dose increased", "Down": "Dose decreased"}}


@app.route("/api/schema")
def schema():
    tr = X.iloc[D["tr"]]
    num = [dict(key=k, label=lab, min=float(tr[k].min()), max=float(tr[k].max()), default=float(tr[k].median())) for k, lab in NUMERIC.items()]
    cat = []
    for k, lab in CATEG.items():
        opts = options_for(k)
        dflt = max(opts, key=lambda o: tr[f"{k}_{o}"].mean())
        if k == "A1Cresult": opts = ["None"] + opts; dflt = "None"   # not measured = all-zero baseline
        lab_of = lambda o: DISPO.get(o, o) if k == "discharge_disposition_id" else CAT_LABELS.get(k, {}).get(o, o)
        cat.append(dict(key=k, label=lab, options=[dict(value=o, label=lab_of(o)) for o in opts], default=dflt))
    return J(dict(numeric=num, categorical=cat, n_test=int(len(YT))))


def build_row(values):
    tr = X.iloc[D["tr"]]
    row = tr.median().copy()
    for k in NUMERIC:
        if k in values: row[k] = float(values[k])
    for k in CATEG:
        if k in values:
            cols = [c for c in X.columns if c.startswith(k + "_")]
            row[cols] = 0.0
            tgt = f"{k}_{values[k]}"
            if tgt in row.index: row[tgt] = 1.0
    return row


def explain(model, row, p, actual=None):
    sv = shap.TreeExplainer(model).shap_values(row.to_frame().T)[0]
    s = pd.Series(sv, index=row.index)
    top = s.reindex(s.abs().sort_values(ascending=False).index)[:10]
    return [dict(feature=k, value=float(row[k]), shap=float(v)) for k, v in top.items()]


def level(strategy, p, p_te):
    hi, mid = np.percentile(p_te, 80), np.percentile(p_te, 50)
    return "High" if p >= hi else ("Medium" if p >= mid else "Low")


@app.route("/api/predict", methods=["POST"])
def predict():
    b = request.get_json(force=True)
    row = build_row(b.get("values", {}))
    Xr = row.to_frame().T[S.columns]
    r = S.score_matrix(Xr, explain=False)[0]
    facs = explain(S.art["xgb"], row, r["risk"])
    return J(dict(risk=r["risk"], level=r["level"], flag=r["flag"], base_rate=float(YT.mean()), factors=facs, model_version=S.version))


@app.route("/api/patient")
def patient():
    n = len(YT)
    i = request.args.get("idx")
    i = int(np.random.randint(n)) if i in (None, "", "random") else max(0, min(int(i), n - 1))
    row = X.iloc[D["te"][i]]
    r = S.score_matrix(row.to_frame().T[S.columns], explain=False)[0]
    p = r["risk"]
    raw = {k: float(row[k]) for k in NUMERIC}
    return J(dict(idx=i, risk=p, level=r["level"], flag=r["flag"], base_rate=float(YT.mean()), actual=int(YT[i]), factors=explain(S.art["xgb"], row, p), numeric=raw,
                  race=META_TE.race_grp[i], gender=META_TE.gender[i], age_group=META_TE.age_group[i]))


# ================= production API v1 (model v2) =================
import io, os, time, uuid
from functools import wraps
from service.scorer import Scorer, ValidationError
from service import clinical, localcheck

S = Scorer()
LOGDIR = common.ROOT / "logs"; LOGDIR.mkdir(exist_ok=True)
MAX_ROWS = 2000


def audit(event, n=0, extra=None):
    """Audit trail without patient data: time, request id, event, number of records."""
    rec = dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S"), id=uuid.uuid4().hex[:10], event=event, n=n, model=S.version, **(extra or {}))
    with open(LOGDIR / "audit.jsonl", "a", encoding="utf8") as f: f.write(json.dumps(rec) + "\n")


def need_key(fn):
    @wraps(fn)
    def w(*a, **k):
        key = os.environ.get("READMIT_API_KEY")
        if key and request.headers.get("X-API-Key") != key:
            return J({"error": "missing or invalid X-API-Key"}), 401
        return fn(*a, **k)
    return w


def records_from_df(df):
    return [{k: (None if (isinstance(v, float) and np.isnan(v)) else v) for k, v in r.items() if k not in ("encounter_id", "patient_nbr", "weight", "readmitted")} for r in df.to_dict("records")]


@app.route("/api/v1/health")
def v1_health(): return J(dict(status="ok", model_version=S.version))


@app.route("/api/v1/model")
@need_key
def v1_model(): return J(S.info())


@app.route("/api/v1/improvement")
def v1_improvement(): return J(json.load(open(RES / "improvement_v3.json")))


@app.route("/api/v1/score", methods=["POST"])
@need_key
def v1_score():
    b = request.get_json(force=True, silent=True) or {}
    recs = b.get("records") or ([b["record"]] if "record" in b else None)
    if not recs: return J({"error": "send {'record': {...}} or {'records': [...]}"}), 400
    if len(recs) > MAX_ROWS: return J({"error": f"max {MAX_ROWS} records per call"}), 413
    try:
        res, X = S.score(recs, explain=bool(b.get("explain", True)))
    except ValidationError as e:
        audit("score_rejected", len(recs)); return J({"error": "validation failed", "details": e.errors}), 422
    audit("score", len(recs), dict(flagged=int(sum(r["flag"] for r in res))))
    return J(dict(model_version=S.version, threshold=S.thr_cost, results=res,
                  disclaimer="Research demonstration. Not a clinical decision tool; a clinician must review any flag."))


@app.route("/api/v1/sample")
def v1_sample():
    n = min(int(request.args.get("n", 50)), 500)
    raw = D["raw"].iloc[D["te"]].sample(n, random_state=int(request.args.get("seed", 7)))
    keep_y = request.args.get("labelled") == "1"
    cols = [c for c in raw.columns if c not in ("weight", "patient_nbr") and (c != "readmitted" or keep_y)]
    raw = pd.concat([raw[cols], D["XH"].loc[raw.index, common.HIST_COLS]], axis=1); cols = list(raw.columns)
    return J(dict(csv=raw[cols].to_csv(index=False), n=n, columns=cols))


@app.route("/results/<path:name>")
def results_file(name):
    if name != "temporal_check.json": return J({"error": "not found"}), 404
    return send_from_directory(RES, name)


@app.route("/api/v1/worklist", methods=["POST"])
@need_key
def v1_worklist():
    b = request.get_json(force=True, silent=True) or {}
    try:
        df = pd.read_csv(io.StringIO(b["csv"]), na_values="?") if "csv" in b else pd.DataFrame(b.get("records", []))
    except Exception as e:
        return J({"error": f"could not read CSV: {e}"}), 400
    if df.empty: return J({"error": "no rows"}), 400
    if len(df) > MAX_ROWS: return J({"error": f"max {MAX_ROWS} rows"}), 413
    recs = records_from_df(df)
    # validate row by row so one bad row doesn't block the list
    ok_idx, rejected = [], []
    for i, r in enumerate(recs):
        e = S.validate(r)
        (rejected.append(dict(row=i, problems=e)) if e else ok_idx.append(i))
    if not ok_idx: return J({"error": "no valid rows", "rejected": rejected[:20]}), 422
    res, X = S.score([recs[i] for i in ok_idx], k=6)
    rows = []
    for i, r in zip(ok_idx, res):
        src = df.iloc[i]; rec = recs[i]
        rows.append(dict(row=i, encounter_id=(int(src["encounter_id"]) if "encounter_id" in df and pd.notna(src.get("encounter_id")) else None),
                         age=src.get("age"), gender=src.get("gender"), facts={k: rec.get(k) for k in clinical.FACT_KEYS if rec.get(k) is not None},
                         flags=clinical.patient_flags(rec), **r))
    rows.sort(key=lambda r: -r["risk"])
    for rank, r in enumerate(rows, 1): r["rank"] = rank
    drift = S.drift(X) if len(X) >= 200 else None  # PSI is unreliable on small batches
    audit("worklist", len(df), dict(scored=len(rows), rejected=len(rejected), flagged=int(sum(r["flag"] for r in rows))))
    alerts = clinical.build_alerts(rows, len(rejected), rejected, drift)
    return J(dict(rows=rows, rejected=rejected[:50], n_rejected=len(rejected), drift=drift, threshold=S.thr_cost, alerts=alerts,
                  summary=dict(scored=len(rows), flagged=int(sum(r["flag"] for r in rows)), high=sum(r["level"] == "High" for r in rows),
                               medium=sum(r["level"] == "Medium" for r in rows), low=sum(r["level"] == "Low" for r in rows))))


_LEVEL_STATS = {}


@app.route("/api/v1/level_stats")
def v1_level_stats():
    """What each risk level has meant on held-out patients: share of patients and the share who really came back."""
    if not _LEVEL_STATS:
        p = S.risk_from_matrix(X.iloc[D["te"]][S.columns]); lv = np.array([S.level(v) for v in p]); y_ = YT
        out = {}
        for name in ("High", "Medium", "Low"):
            m = lv == name
            out[name] = dict(share=float(m.mean()), returned=float(y_[m].mean()), n=int(m.sum()), returned_n=int(y_[m].sum()))
        order = np.argsort(-p); cum = np.cumsum(y_[order]); curve = []
        for share in [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50]:
            k = max(1, int(share * len(p))); curve.append(dict(share=share, returned=float(cum[k - 1] / k), caught=float(cum[k - 1] / y_.sum())))
        _LEVEL_STATS.update(curve=curve, levels=out, overall=float(y_.mean()), flag_threshold=S.thr_cost,
                            flagged=dict(share=float((p >= S.thr_cost).mean()), returned=float(y_[p >= S.thr_cost].mean()), caught=float(y_[p >= S.thr_cost].sum() / y_.sum())))
    return J(_LEVEL_STATS)


@app.route("/api/v1/validate", methods=["POST"])
@need_key
def v1_validate():
    """Score a site's own labelled discharges and report how the model behaves there."""
    b = request.get_json(force=True, silent=True) or {}
    try: df = pd.read_csv(io.StringIO(b["csv"]), na_values="?")
    except Exception as e: return J({"error": f"could not read CSV: {e}"}), 400
    if df.empty: return J({"error": "no rows"}), 400
    if len(df) > 20000: return J({"error": "max 20000 rows"}), 413
    col, yy = localcheck.outcome(df)
    if col is None: return J({"error": "Add a column named readmitted (values <30 / >30 / NO, or 1 / 0) with what actually happened."}), 400
    recs = records_from_df(df)
    ok = [i for i, r in enumerate(recs) if not S.validate(r) and pd.notna(yy.iloc[i])]
    if len(ok) < 20: return J({"error": f"Only {len(ok)} usable rows with an outcome; need at least 20 (300+ recommended)."}), 422
    X_ = S.featurize([recs[i] for i in ok]); p = S.risk_from_matrix(X_)
    groups = {k: df[k].iloc[ok].values for k in ("age", "gender") if k in df.columns}
    res = localcheck.local_check(p, yy.iloc[ok].values, S.thr_cost, groups)
    res.update(rows_in_file=int(len(df)), rows_used=len(ok), rows_skipped=int(len(df) - len(ok)), outcome_column=col, model_version=S.version)
    audit("validate", len(df), dict(used=len(ok)))
    return J(res)


def warm():
    for k in [("XGB", "none"), ("XGB", "class_weight")]: run(*k)
    print("warm-up done", flush=True)


if __name__ == "__main__":
    threading.Thread(target=warm, daemon=True).start()
    app.run(host="127.0.0.1", port=8501, threaded=True)

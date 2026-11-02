"""Discharge Planning Board: who is likely to need a facility instead of going home?  Run: python code/postacute/app.py  (port 8502)"""
import io, json, os, sys, time, uuid
from pathlib import Path
import numpy as np, pandas as pd, joblib, shap
from flask import Flask, jsonify, request, send_from_directory
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import accounts
import common
import run_ny
from features import build, TYPE, SOURCE, FACILITY, HOME

ROOT = common.ROOT
RES = json.load(open(ROOT / "results/postacute/postacute_results.json"))
ART = joblib.load(ROOT / "models/postacute_model.joblib")
COLS, MODEL, ISO, THR = ART["columns"], ART["model"], ART["iso"], ART["thr"]
EXPL = shap.TreeExplainer(MODEL)
app = Flask(__name__, static_folder="static", static_url_path="/static")
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # uploads above 2 MB are refused
SHARE = __name__ == "__main__" and "--share" in sys.argv   # let other computers on the network connect (HTTPS)
accounts.init_app(app, tls=SHARE)
LOG = ROOT / "logs"; LOG.mkdir(exist_ok=True)

D = common.load(); RAW = D["raw"]
USABLE = RAW.discharge_disposition_id.isin(FACILITY | HOME).values
XALL, _ = build(RAW, COLS, ART["top_spec"])
TE = np.intersect1d(D["te"], np.where(USABLE)[0])
YALL = RAW.discharge_disposition_id.isin(FACILITY).astype(int).values
BASE = float(YALL[TE].mean())
REQUIRED = ["age", "gender", "race", "admission_type_id", "admission_source_id", "payer_code", "medical_specialty", "diag_1",
            "number_outpatient", "number_emergency", "number_inpatient", "patient_nbr", "encounter_id", "time_in_hospital"]


def J(o): return jsonify(json.loads(json.dumps(o, default=lambda x: x.item() if hasattr(x, "item") else str(x))))
def audit(event, n=0):
    with open(LOG / "postacute_audit.jsonl", "a", encoding="utf8") as f: f.write(json.dumps(dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S"), id=uuid.uuid4().hex[:8], event=event, n=n)) + "\n")


def risk(X): return ISO.predict(MODEL.predict_proba(X[COLS].values)[:, 1])


def plain(feature, value):
    v = float(value)
    if feature == "age_num": return f"Age {int(v - 5)}–{int(v + 5)}"
    if feature == "prior_los_mean": return "No earlier stays on record" if v < 0 else f"Earlier stays averaged {v:.0f} days"
    if feature == "prior_enc": return f"{int(v)} earlier admission{'s' if v != 1 else ''}"
    if feature == "prior_long": return f"{int(v)} earlier stay{'s' if v != 1 else ''} of 7+ days"
    if feature.startswith("number_"): return f"{int(v)} {feature[7:]} visit{'s' if v != 1 else ''} in the past year"
    for pre, lab in (("payer_", "Insurance"), ("diag_", "Primary diagnosis"), ("spec_", "Admitting specialty"), ("admission_source_", "Admitted via"), ("admission_type_", "Admission type"), ("gender_", "Gender"), ("race_", "Race")):
        if feature.startswith(pre):
            name = feature[len(pre):]; name = {"MC": "Medicare", "MD": "Medicaid", "SP": "Self-pay", "HM": "HMO", "BC": "Blue Cross", "CP": "Commercial", "UN": "Unknown"}.get(name, name) if pre == "payer_" else name
            return f"{lab}: {name}" if v >= 0.5 else f"{lab} is not {name}"
    return feature


def ARTEFACT_FILTER(feature, value):
    """Show a yes/no fact only when it is true for this patient."""
    return not (feature.split("_")[0] in ("gender", "race", "diag", "spec", "admission", "payer") and value < 0.5)


def explain(X, k=4):
    sv = EXPL.shap_values(X[COLS].values); out = []
    for i in range(len(X)):
        s = pd.Series(sv[i], index=COLS); top = s.reindex(s.abs().sort_values(ascending=False).index)
        picks = [(f, e) for f, e in top.items() if ARTEFACT_FILTER(f, X.iloc[i][f])][:k]
        out.append([dict(text=plain(f, X.iloc[i][f]), effect=float(e)) for f, e in picks])
    return out


@app.route("/")
def index(): return send_from_directory(app.static_folder, "index.html")


@app.route("/api/info")
def info():
    return J(dict(version="1.0", trained=ART["trained_at"], base_rate=BASE, threshold=THR, metrics=RES["final"], n=RES["n"], prevalence=RES["prevalence"]))


@app.route("/api/results")
def results(): return J(RES)


@app.route("/api/system-eval")
def system_eval(): return J(json.load(open(ROOT / "results/postacute/system_eval.json")))


@app.route("/api/repro")
def repro(): return J(json.load(open(ROOT / "results/expA_reproduction.json"))["repro"])


@app.route("/api/sample")
def sample():
    n = min(int(request.args.get("n", 300)), 500)
    idx = np.random.default_rng(int(request.args.get("seed", 3))).choice(TE, n, replace=False)
    cols = REQUIRED
    return J(dict(csv=RAW.iloc[idx][cols].to_csv(index=False), n=n))


_DEMO = {}


def demo_list():
    """Today's demo worklist, scored the same way as /api/board, so a search shows the same number as the list."""
    if not _DEMO:
        idx = np.random.default_rng(3).choice(TE, 300, replace=False)
        df = RAW.iloc[idx][REQUIRED].reset_index(drop=True)
        X, _ = build(df, COLS, ART["top_spec"])
        for i, e in enumerate(df.encounter_id): _DEMO[int(e)] = X.iloc[[i]]
    return _DEMO


@app.route("/api/patient/<int:number>")
def patient(number):
    """Find one record by the number shown on the worklist (admission) or by the patient number."""
    hit = np.where(USABLE & (RAW.encounter_id.values == number))[0]
    if not len(hit):
        hit = np.where(USABLE & (RAW.patient_nbr.values == number))[0]
    if not len(hit):
        return jsonify(error=f"No record found for number {number}."), 404
    i = int(hit[np.argmax(RAW.encounter_id.values[hit])])  # their latest admission
    eid = int(RAW.encounter_id.iloc[i])
    X = demo_list().get(eid, XALL.iloc[[i]]); p = float(risk(X)[0]); row = X.iloc[0]
    values = {k: int(round(float(row[k]))) for k, *_ in NUMERIC}
    for pre in ("admission_type", "admission_source", "payer", "spec", "diag", "gender", "race"):
        on = [c[len(pre) + 1:] for c in COLS if c.startswith(pre + "_") and row[c] > 0.5]
        if on: values[pre] = on[0]
    audit("lookup", 1)
    return J(dict(encounter_id=eid, patient_nbr=int(RAW.patient_nbr.iloc[i]), values=values, risk=p, base_rate=BASE, reasons=explain(X, 5)[0]))


_CMP = {}


@app.route("/api/compare")
def compare():
    """Model vs the simple rules a planner could use instead, on held-out admissions."""
    if not _CMP:
        Xt = XALL.iloc[TE]; yt = YALL[TE]; n = len(yt); pos = yt.sum()
        p = risk(Xt); age = Xt.age_num.values + np.random.default_rng(0).random(n)
        def curve(score):
            o = np.argsort(-score, kind="stable"); cum = np.cumsum(yt[o]); ks = [max(1, int(s / 100 * n)) for s in range(1, 61)]
            return [float(cum[k - 1] / pos) for k in ks], [float(cum[k - 1] / k) for k in ks]
        mc, mp = curve(p); ac, ap = curve(age)
        def rule(mask): return dict(share=float(mask.mean()), precision=float(yt[mask].mean()), caught=float(yt[mask].sum() / pos))
        src = Xt["admission_source_Transfer from facility"].values > 0.5 if "admission_source_Transfer from facility" in Xt else np.zeros(n, bool)
        from sklearn.metrics import roc_auc_score
        _CMP.update(age_auc=float(roc_auc_score(yt, Xt.age_num.values)), model_auc=float(roc_auc_score(yt, p)), shares=list(range(1, 61)), model=dict(caught=mc, precision=mp), age=dict(caught=ac, precision=ap), base=float(yt.mean()), n=int(n),
                    rules=[dict(name="Age 75 or older", **rule(Xt.age_num.values >= 75)), dict(name="Transferred in from another facility", **rule(src)),
                           dict(name="Either of those", **rule((Xt.age_num.values >= 75) | src))])
    return J(_CMP)


@app.route("/api/board", methods=["POST"])
def board():
    b = request.get_json(force=True, silent=True) or {}
    try: df = pd.read_csv(io.StringIO(b["csv"]), na_values="?")
    except Exception as e: return J({"error": f"Could not read the file: {e}"}), 400
    miss = [c for c in REQUIRED if c not in df.columns]
    if miss: return J({"error": "These columns are missing: " + ", ".join(miss) + ". Download the template to see the layout."}), 400
    if len(df) > 2000: return J({"error": "Please upload at most 2,000 admissions at a time."}), 413
    df = df.reset_index(drop=True)
    bad = []
    for c in ("encounter_id", "patient_nbr", "number_outpatient", "number_emergency", "number_inpatient", "time_in_hospital"):
        m = pd.to_numeric(df[c], errors="coerce").isna()
        bad += [dict(row=int(i) + 2, problem=f"{c.replace('_', ' ')} is missing or not a number") for i in df.index[m][:5]]
    if bad: return J({"error": "Some rows need fixing before they can be scored: " + "; ".join(f"row {x['row']}: {x['problem']}" for x in bad[:5])}), 422
    X, _ = build(df, COLS, ART["top_spec"]); p = risk(X); ex = explain(X)
    rows = [dict(row=i, encounter_id=int(df.encounter_id[i]), age=str(df.age[i]), gender=str(df.gender[i]), admission=TYPE.get(df.admission_type_id[i], "Other"),
                 source=SOURCE.get(df.admission_source_id[i], "Other"), diag=common._icd(df.diag_1[i]), risk=float(p[i]), reasons=ex[i]) for i in range(len(df))]
    rows.sort(key=lambda r: -r["risk"])
    for k, r in enumerate(rows, 1): r["rank"] = k
    audit("board", len(df))
    return J(dict(rows=rows, base_rate=BASE, curve=RES["capacity_curve"]))


NUMERIC = [("age_num", "Age (years)", 5, 95, 75, 10), ("number_inpatient", "Inpatient stays, past year", 0, 10, 0, 1), ("number_emergency", "Emergency visits, past year", 0, 10, 0, 1),
           ("number_outpatient", "Outpatient visits, past year", 0, 10, 0, 1), ("prior_enc", "Earlier admissions on record", 0, 10, 0, 1), ("prior_los_mean", "Average length of earlier stays (days)", -1, 14, -1, 1)]


@app.route("/api/schema")
def schema():
    cats = {}
    for pre, lab in (("admission_type", "Admission type"), ("admission_source", "Admitted via"), ("payer", "Insurance"), ("spec", "Admitting specialty"), ("diag", "Primary diagnosis group"), ("gender", "Gender"), ("race", "Race")):
        cats[pre] = dict(label=lab, options=[c[len(pre) + 1:] for c in COLS if c.startswith(pre + "_")])
    return J(dict(numeric=[dict(key=k, label=l, min=a, max=b, default=d, step=s) for k, l, a, b, d, s in NUMERIC], categorical=cats))


def typed_row(v):
    """One model input row from the one-patient form."""
    row = pd.Series(0.0, index=COLS)
    for k, *_ in NUMERIC:
        if k in v: row[k] = float(v[k])
    row["prior_long"] = 0.0
    for pre, val in v.items():
        c = f"{pre}_{val}"
        if c in row.index and pre not in dict((n[0], 1) for n in NUMERIC): row[c] = 1.0
    return row.to_frame().T


# ---------- patients that staff added to the worklist
TYPED_FROM = 900_000_000  # numbers given to typed patients; far above any record number


def feature_row(number, body):
    """A saved record is scored from its own data; a typed patient from the saved answers."""
    if "values" in body: return typed_row(body["values"])
    hit = np.where(USABLE & (RAW.encounter_id.values == number))[0]
    return demo_list().get(number, XALL.iloc[[int(hit[0])]]) if len(hit) else None


def list_entry(number, X):
    one = X.iloc[0]
    def chosen(pre):
        return next((c[len(pre) + 1:] for c in COLS if c.startswith(pre + "_") and one[c] > 0.5), "Not given")
    low = int(one["age_num"]) // 10 * 10
    return dict(row=f"s{number}", saved=True, encounter_id=number, age=f"[{low}-{low + 10})", gender=chosen("gender"), admission=chosen("admission_type"),
                source=chosen("admission_source"), diag=chosen("diag"), risk=float(risk(X)[0]), reasons=explain(X)[0])


@app.route("/api/saved")
def saved_list():
    rows = []
    for r in accounts.db().execute("SELECT patient, body FROM saved ORDER BY id"):
        X = feature_row(r["patient"], json.loads(r["body"]))
        if X is not None: rows.append(list_entry(r["patient"], X))
    return J(dict(rows=rows))


@app.route("/api/saved", methods=["POST"])
def save_patient():
    b = accounts.body(); db = accounts.db()
    number, values = b.get("number"), b.get("values")
    if isinstance(number, int) and 0 < number < TYPED_FROM and feature_row(number, {}) is not None:
        body = {}
    elif isinstance(values, dict):
        try:
            for k, _, low, high, *_ in NUMERIC:
                if not low <= float(values[k]) <= high: raise ValueError(k)
        except (KeyError, TypeError, ValueError):
            return jsonify(error="Check the patient's details and try again."), 400
        known = {n[0] for n in NUMERIC} | {"admission_type", "admission_source", "payer", "spec", "diag", "gender", "race"}
        number, body = None, {"values": {k: v for k, v in values.items() if k in known and len(str(v)) <= 60}}
    else:
        return jsonify(error="No record found for that number."), 404
    if number is None or not db.execute("SELECT 1 FROM saved WHERE patient=?", (number,)).fetchone():
        cur = db.execute("INSERT INTO saved(patient, body, by, at) VALUES(?,?,?,?)", (number, json.dumps(body), accounts.g.user["username"], time.strftime("%Y-%m-%d %H:%M:%S")))
        if number is None:
            number = TYPED_FROM + cur.lastrowid
            db.execute("UPDATE saved SET patient=? WHERE id=?", (number, cur.lastrowid))
        accounts.log("added to the worklist", number)
        db.commit()
    return jsonify(ok=True, number=number)


@app.route("/api/saved/<int:number>", methods=["DELETE"])
def unsave_patient(number):
    db = accounts.db()
    if not db.execute("DELETE FROM saved WHERE patient=?", (number,)).rowcount:
        return jsonify(error="That patient was not added by staff."), 404
    if number >= TYPED_FROM:  # a typed patient exists only here, so their plan and bookings go too
        db.execute("DELETE FROM plans WHERE patient=?", (number,)); db.execute("DELETE FROM appts WHERE patient=?", (number,))
    accounts.log("removed from the worklist", number)
    db.commit()
    return jsonify(ok=True)


@app.route("/api/predict", methods=["POST"])
def predict():
    v = (request.get_json(force=True, silent=True) or {}).get("values", {})
    X = typed_row(v); p = float(risk(X)[0]); audit("predict", 1)
    return J(dict(risk=p, base_rate=BASE, reasons=explain(X, 5)[0]))


# ---------- recent data: New York 2021-2023 (separate model, see run_ny.py)
NY_RES = json.load(open(ROOT / "results/postacute/ny_results.json"))
NY = joblib.load(ROOT / "models/ny_model.joblib")


@app.route("/api/ny")
def ny(): return J(dict(NY_RES, options=NY["options"]))


@app.route("/api/ny/predict", methods=["POST"])
def ny_predict():
    v = (request.get_json(silent=True) or {}).get("values") or {}
    bad = [f for f in run_ny.FIELDS if v.get(f) not in NY["options"][f]]
    if bad: return jsonify(error="Choose a listed value for: " + ", ".join(bad)), 400
    x = run_ny.encode(pd.DataFrame([{f: v[f] for f in run_ny.FIELDS}]), NY["columns"])
    p = float(NY["iso"].predict(NY["model"].predict_proba(x)[:, 1])[0])
    audit("ny_predict", 1)
    return J({"risk": p, "base_rate": NY["base_rate"]})


if __name__ == "__main__":
    app.run(host="0.0.0.0" if SHARE else "127.0.0.1", port=int(os.environ.get("PORT", 8502)), threaded=True, ssl_context="adhoc" if SHARE else None)

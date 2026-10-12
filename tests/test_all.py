"""Run:  python -m pytest tests -q     (needs data/raw/diabetic_data.csv and models/readmission_v2.joblib)"""
import sys, json
from pathlib import Path
import numpy as np, pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code")); sys.path.insert(0, str(ROOT / "code" / "web"))
import common
from service.scorer import Scorer, ValidationError

GOOD = dict(age="[70-80)", gender="Female", admission_type_id=1, discharge_disposition_id=1, admission_source_id=7, time_in_hospital=4,
            num_lab_procedures=40, num_procedures=1, num_medications=14, number_outpatient=0, number_emergency=0, number_inpatient=0,
            number_diagnoses=8, diag_1="250.01")


@pytest.fixture(scope="module")
def D(): return common.load()


@pytest.fixture(scope="module")
def S(): return Scorer()


def test_patient_level_split_has_no_overlap(D):
    g = D["meta"].patient_nbr.values
    assert not set(g[D["tr"]]) & set(g[D["te"]])
    assert not set(g[D["tr"]]) & set(g[D["va"]])
    assert not set(g[D["va"]]) & set(g[D["te"]])


def test_excluded_dispositions_removed(D):
    assert not D["raw"].discharge_disposition_id.isin({11, 13, 14, 19, 20, 21}).any()


def test_raw_record_scores_equal_training_matrix(D, S):
    idx = D["te"][:50]
    raw = D["raw"].iloc[idx].join(D["XH"].loc[D["raw"].index[idx], common.HIST_COLS])
    recs = [{k: (None if (isinstance(v, float) and np.isnan(v)) else v) for k, v in r.items() if k not in ("encounter_id", "patient_nbr", "weight", "readmitted")} for r in raw.to_dict("records")]
    p_raw = np.array([r["risk"] for r in S.score(recs, explain=False)[0]])
    p_mat = S.risk_from_matrix(D["XH"].iloc[idx])
    assert np.allclose(p_raw, p_mat)


def test_more_prior_admissions_raises_risk(S):
    lo = S.score([GOOD], explain=False)[0][0]["risk"]
    hi = S.score([{**GOOD, "number_inpatient": 6}], explain=False)[0][0]["risk"]
    assert hi > lo


def test_risk_is_probability_and_levels_valid(S):
    r = S.score([GOOD, {**GOOD, "number_inpatient": 8}])[0]
    assert all(0 <= x["risk"] <= 1 and x["level"] in ("Low", "Medium", "High") for x in r)
    assert len(r[0]["factors"]) == 5


@pytest.mark.parametrize("bad", [{"age": "[200-210)"}, {**GOOD, "time_in_hospital": 99}, {**GOOD, "gender": "x"},
                                 {**GOOD, "discharge_disposition_id": 11}, {**GOOD, "insulin": "Maybe"}])
def test_invalid_records_rejected(S, bad):
    with pytest.raises(ValidationError):
        S.score([bad])


def test_threshold_and_model_info(S):
    i = S.info()
    assert 0 < i["threshold_cost"] < 1 and i["version"] == "3.0"


def test_history_features_use_only_earlier_encounters(D):
    H = common.history_features(D["raw"]); raw = D["raw"]
    first = raw.sort_values(["patient_nbr", "encounter_id"]).groupby("patient_nbr").head(1).index
    assert (H.loc[first, ["prior_enc", "prior_bounce", "prev_was_bounce", "prior_los_sum"]] == 0).all().all()
    # a patient's own label never leaks into their own row
    row = raw.index[(raw.readmitted == "<30")][0]
    assert H.loc[row, "prior_bounce"] <= H.loc[row, "prior_enc"]


def test_prior_bounce_raises_risk(S):
    lo = S.score([{**GOOD, "prior_enc": 1, "prior_bounce": 0, "prev_was_bounce": 0}], explain=False)[0][0]["risk"]
    hi = S.score([{**GOOD, "prior_enc": 3, "prior_bounce": 2, "prev_was_bounce": 1}], explain=False)[0][0]["risk"]
    assert hi > lo


def test_drift_flags_shifted_population(D, S):
    X = D["XH"].iloc[D["te"][:500]].copy()
    assert S.drift(X)["number_inpatient"]["status"] in ("ok", "watch")
    X["number_inpatient"] = 9
    assert S.drift(X)["number_inpatient"]["status"] == "alert"


def test_v3_better_than_phase1_and_calibrated():
    r = json.load(open(ROOT / "results" / "improvement_v3.json"))
    assert r["delta_vs_phase1"]["auc_ci"][0] > 0     # AUC gain over Phase I is statistically real
    assert r["delta_vs_v2"]["auc_ci"][0] > -0.002    # and not worse than v2
    assert r["v3"]["ece"] < 0.03                     # probabilities stay calibrated


@pytest.fixture(scope="module")
def client():
    import server
    server.app.config["TESTING"] = True
    return server.app.test_client()


def test_api_health_and_model(client):
    assert client.get("/api/v1/health").get_json()["status"] == "ok"
    assert client.get("/api/v1/model").get_json()["version"] == "3.0"


def test_api_score_ok_and_422(client):
    r = client.post("/api/v1/score", json={"record": GOOD}); j = r.get_json()
    assert r.status_code == 200 and "disclaimer" in j and 0 <= j["results"][0]["risk"] <= 1
    assert client.post("/api/v1/score", json={"record": {"age": "bad"}}).status_code == 422
    assert client.post("/api/v1/score", json={}).status_code == 400


def test_api_worklist_ranks_and_isolates_bad_rows(client):
    csv = client.get("/api/v1/sample?n=40").get_json()["csv"]
    lines = csv.strip().split("\n"); lines.append(lines[1].replace("[", "[999-", 1))   # corrupt one row's age
    j = client.post("/api/v1/worklist", json={"csv": "\n".join(lines)}).get_json()
    risks = [r["risk"] for r in j["rows"]]
    assert risks == sorted(risks, reverse=True) and j["summary"]["scored"] == 40 and j["n_rejected"] == 1


def test_api_key_enforced(client, monkeypatch):
    monkeypatch.setenv("READMIT_API_KEY", "secret")
    assert client.get("/api/v1/model").status_code == 401
    assert client.get("/api/v1/model", headers={"X-API-Key": "secret"}).status_code == 200


def test_clinical_flags_and_alerts():
    from service import clinical
    f = clinical.patient_flags({"number_inpatient": 4, "prior_bounce": 1, "num_medications": 25, "A1Cresult": ">8", "time_in_hospital": 9})
    assert {x["code"] for x in f} >= {"bounce", "frequent", "meds", "a1c", "longstay"}
    assert clinical.patient_flags({"number_inpatient": 0, "num_medications": 5}) == []
    rows = [dict(level="High", flags=[dict(code="bounce")]), dict(level="Low", flags=[])]
    al = clinical.build_alerts(rows, 2, [dict(row=0, problems=["age must be..."])], None)
    ids = [a["id"] for a in al]
    assert ids[0] == "high" and "rejected" in ids and ids[-1] == "caution"   # most urgent first, standing caution last


def test_worklist_returns_alerts_facts_and_level_stats(client):
    csv = client.get("/api/v1/sample?n=250").get_json()["csv"]
    j = client.post("/api/v1/worklist", json={"csv": csv}).get_json()
    assert j["alerts"] and all("severity" in a and "title" in a for a in j["alerts"])
    assert all("facts" in r and "flags" in r and r["factors"] and "key" in r["factors"][0] for r in j["rows"])
    st = client.get("/api/v1/level_stats").get_json()["levels"]
    assert st["High"]["returned"] > st["Medium"]["returned"] > st["Low"]["returned"]   # levels mean something on held-out patients


def test_status_matches_followup_flag():
    from service.scorer import Scorer
    s = Scorer()
    for p in (0.02, 0.10, 0.149, 0.15, 0.16, 0.5):
        assert (s.level(p) == "High") == (p >= s.thr_cost)


def test_plain_problem_wording():
    from service.clinical import plain_problem
    assert "[" not in plain_problem("insulin must be one of ['No', 'Up']")
    assert plain_problem("time_in_hospital is required") == "time in hospital is missing"


def test_local_check_detects_overprediction():
    import numpy as np
    from service.localcheck import local_check, outcome
    import pandas as pd
    rng = np.random.default_rng(0); y = (rng.random(2000) < 0.08).astype(int)
    p = np.clip(0.08 + 0.1 * y * rng.random(2000) + 0.04, 0.01, 0.9)
    r = local_check(p, y, 0.15)
    assert r["mean_predicted"] > r["observed_rate"] and "high" in r["message"]
    assert r["recalibration"]["brier_after_cv"] <= r["brier"]
    assert local_check(p[:30], np.zeros(30, int), 0.15)["too_small"]
    col, o = outcome(pd.DataFrame({"readmitted": ["<30", "NO", ">30", "x"]}))
    assert col == "readmitted" and list(o[:3]) == [1, 0, 0] and np.isnan(o[3])

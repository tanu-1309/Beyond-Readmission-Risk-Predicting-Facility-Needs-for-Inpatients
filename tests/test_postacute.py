"""Tests for the post-acute (facility vs home) project."""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd, pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code")); sys.path.insert(0, str(ROOT / "code" / "postacute"))
import common
from features import build, FACILITY, HOME

FORBIDDEN = ("time_in_hospital", "num_lab", "num_proc", "num_med", "number_diag", "discharge", "readmitted", "insulin", "A1C", "metformin")


@pytest.fixture(scope="module")
def data():
    D = common.load(); X, top = build(D["raw"]); return D, X


def test_no_stay_or_discharge_information_in_features(data):
    _, X = data
    assert not [c for c in X.columns if any(c.startswith(f) or f in c for f in FORBIDDEN)]


def test_history_uses_only_earlier_encounters():
    raw = pd.DataFrame(dict(patient_nbr=[1, 1, 1, 2], encounter_id=[30, 10, 20, 5], time_in_hospital=[9, 2, 4, 3]))
    from features import history
    h = history(raw)
    # patient 1 by encounter order: 10 (2d), 20 (4d), 30 (9d)
    assert h.prior_enc.tolist() == [2, 0, 1, 0]
    assert h.prior_los_mean.tolist() == [3.0, -1.0, 2.0, -1.0]
    assert h.prior_long.tolist() == [0, 0, 0, 0]


def test_patient_level_split_has_no_overlap(data):
    D, _ = data; p = D["raw"].patient_nbr.values
    assert not set(p[D["tr"]]) & set(p[D["te"]]) and not set(p[D["va"]]) & set(p[D["te"]])


def test_target_groups_do_not_overlap():
    assert not FACILITY & HOME


def test_results_file_and_model_beat_simple_reference():
    r = json.load(open(ROOT / "results/postacute/postacute_results.json"))
    assert r["final"]["calibrated"]["roc_auc"] > r["simple_reference"]["roc_auc"] + 0.02
    assert r["final"]["auc_ci"][0] > 0.7
    assert r["imbalance"]["SMOTE"]["at_0_5"]["roc_auc"] <= r["imbalance"]["none"]["at_0_5"]["roc_auc"]


def test_app_endpoints():
    import app as A
    c = A.app.test_client()
    s = c.get("/api/sample?n=40").get_json()
    b = c.post("/api/board", json={"csv": s["csv"]}).get_json()
    assert len(b["rows"]) == 40 and b["rows"][0]["rank"] == 1 and b["rows"][0]["risk"] >= b["rows"][-1]["risk"]
    bad = c.post("/api/board", json={"csv": "a,b\n1,2"}); assert bad.status_code == 400 and "missing" in bad.get_json()["error"]
    p = c.post("/api/predict", json={"values": {"age_num": 85, "payer": "MC", "admission_source": "Transfer from facility"}}).get_json()
    q = c.post("/api/predict", json={"values": {"age_num": 25}}).get_json()
    assert p["risk"] > q["risk"] and 0 <= q["risk"] <= 1


def test_compare_model_beats_age_only_and_random():
    import app as A
    c = A.app.test_client().get("/api/compare").get_json()
    assert c["model_auc"] > c["age_auc"] + 0.03
    for k in (9, 19, 29):      # 10%, 20%, 30% of admissions
        assert c["model"]["caught"][k] > c["age"]["caught"][k] > (k + 1) / 100
    assert all(a <= b for a, b in zip(c["model"]["caught"], c["model"]["caught"][1:]))


def test_recent_data_model_and_endpoints():
    import app as A
    c = A.app.test_client()
    r = c.get("/api/ny").get_json()
    assert r["final"]["roc_auc"] > r["age_auc"]
    v = {k: opts[0] for k, opts in r["options"].items()}
    assert 0 <= c.post("/api/ny/predict", json={"values": v}).get_json()["risk"] <= 1
    assert c.post("/api/ny/predict", json={"values": dict(v, gender="x")}).status_code == 400


def test_bad_patient_id_and_oversized_upload_are_refused():
    import app as A
    c = A.app.test_client()
    csv = c.get("/api/sample?n=3").get_json()["csv"].splitlines()
    cells = csv[1].split(",")
    cells[csv[0].split(",").index("encounter_id")] = "abc"
    r = c.post("/api/board", json={"csv": "\n".join([csv[0], ",".join(cells)])})
    assert r.status_code == 422 and "encounter id" in r.get_json()["error"]
    assert c.post("/api/board", json={"csv": "x" * (3 * 1024 * 1024)}).status_code in (400, 413)


def test_system_evaluation_is_available():
    import app as A
    d = A.app.test_client().get("/api/system-eval").get_json()
    assert len(d["cases"]) == 4 and d["resources"]["api_cost"] == 0
    assert d["robustness"][0]["roc_auc"] >= max(r["roc_auc"] for r in d["robustness"][1:]) - 0.005

"""Sign-in security and sharing between staff."""
import secrets

import app as A

PASS = secrets.token_urlsafe(12)   # throwaway password, new on every run
START = "2030-01-02T09:00:00.000Z"


def client():
    return A.app.test_client()


def csrf(c):
    return {"X-CSRF": c.get("/api/me").get_json()["csrf"]}


def admin():
    c = client()
    assert c.post("/api/setup", json={"username": "boss", "password": PASS}).status_code == 200
    return c


def staff(boss, name="nurse1"):
    assert boss.post("/api/admin/users", json={"username": name, "password": PASS, "role": "staff"}, headers=csrf(boss)).status_code == 200
    c = client()
    assert c.post("/api/login", json={"username": name, "password": PASS}).status_code == 200
    return c


def test_everything_needs_sign_in():
    c = client()
    for path in ("/api/state", "/api/sample?n=3", "/api/results", "/api/admin/users"):
        assert c.get(path).status_code == 401
    assert c.post("/api/predict", json={"values": {}}).status_code == 401


def test_setup_only_once_and_only_from_server():
    assert client().post("/api/setup", json={"username": "x1x", "password": PASS}, environ_base={"REMOTE_ADDR": "10.0.0.9"}).status_code == 403
    admin()
    assert client().post("/api/setup", json={"username": "intruder", "password": PASS}).status_code == 403


def test_short_password_refused():
    assert client().post("/api/setup", json={"username": "boss", "password": "short"}).status_code == 400


def test_staff_share_data_but_cannot_administer():
    boss = admin()
    one, two = staff(boss, "nurse1"), staff(boss, "nurse2")
    plan = {"steps": [True, False, False], "note": "call family", "how": {"0": {"outcome": "Done", "at": START}}}
    assert one.put("/api/plan/42", json=plan, headers=csrf(one)).status_code == 200
    seen = two.get("/api/state").get_json()["plans"]["42"]
    assert seen["note"] == "call family" and seen["by"] == "nurse1"
    assert one.get("/api/admin/users").status_code == 403


def test_two_people_cannot_take_the_same_time():
    boss = admin()
    nurse = staff(boss)
    booking = {"id": 1, "service": "case", "start": START}
    assert boss.post("/api/appts", json=booking, headers=csrf(boss)).status_code == 200
    assert nurse.post("/api/appts", json=dict(booking, id=2), headers=csrf(nurse)).status_code == 409


def test_changes_need_the_security_token_and_valid_input():
    boss = admin()
    booking = {"id": 1, "service": "case", "start": START}
    assert boss.post("/api/appts", json=booking).status_code == 403
    assert boss.post("/api/appts", json=dict(booking, service="<img>"), headers=csrf(boss)).status_code == 400
    assert boss.put("/api/plan/1", json={"steps": "yes"}, headers=csrf(boss)).status_code == 400


def test_lockout_after_wrong_passwords():
    boss = admin()
    staff(boss)
    c = client()
    for _ in range(5):
        assert c.post("/api/login", json={"username": "nurse1", "password": "wrong-password"}).status_code == 401
    assert c.post("/api/login", json={"username": "nurse1", "password": PASS}).status_code == 429


def test_turned_off_account_is_signed_out_at_once():
    boss = admin()
    nurse = staff(boss)
    assert boss.post("/api/admin/users/nurse1", json={"active": False}, headers=csrf(boss)).status_code == 200
    assert nurse.get("/api/state").status_code == 401


def test_passwords_are_not_stored_in_plain_text():
    admin()
    with open(A.app.config["DESK_DB"], "rb") as f:
        assert PASS.encode() not in f.read()


def test_email_address_works_as_user_name():
    assert client().post("/api/setup", json={"username": "Lead.Nurse@example.org", "password": PASS}).status_code == 200
    assert client().post("/api/login", json={"username": "lead.nurse@example.org", "password": PASS}).status_code == 200


def test_patient_search_needs_sign_in():
    assert client().get("/api/patient/78538998").status_code == 401


def test_save_to_worklist_is_shared_checked_and_removable():
    assert client().get("/api/saved").status_code == 401
    boss = admin()
    nurse = staff(boss)
    values = {"age_num": 85, "diag": "Injury", "number_inpatient": 1, "number_emergency": 0, "number_outpatient": 0, "prior_enc": 1, "prior_los_mean": 6}
    assert nurse.post("/api/saved", json={"values": values}).status_code == 403  # no security token
    assert nurse.post("/api/saved", json={"values": dict(values, age_num=999)}, headers=csrf(nurse)).status_code == 400
    number = nurse.post("/api/saved", json={"values": values}, headers=csrf(nurse)).get_json()["number"]
    row = boss.get("/api/saved").get_json()["rows"][0]
    assert row["encounter_id"] == number and row["diag"] == "Injury" and row["risk"] > 0.4
    assert number in boss.get("/api/state").get_json()["saved"]
    assert nurse.delete(f"/api/saved/{number}", headers=csrf(nurse)).status_code == 200
    assert boss.get("/api/saved").get_json()["rows"] == []

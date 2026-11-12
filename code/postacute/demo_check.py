"""Run before presenting: checks the live demo from input to output.

Start the app first (python code/postacute/app.py), then: python code/postacute/demo_check.py
"""
import getpass
import http.cookiejar
import json
import sys
import urllib.error
import urllib.request

URL = "http://127.0.0.1:8502"
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
CSRF = {}


def call(path, body=None):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body else None,
                                 headers=dict({"Content-Type": "application/json"}, **CSRF))
    try:
        with OPENER.open(req, timeout=120) as r:
            text = r.read().decode()
            return r.status, (json.loads(text) if r.headers.get_content_type() == "application/json" else text)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


BASE = dict(age_num=75, number_inpatient=0, number_emergency=0, number_outpatient=0, prior_enc=0, prior_los_mean=-1,
            admission_type="Emergency", admission_source="Emergency room", payer="MC", spec="InternalMedicine",
            diag="Circulatory", gender="Female", race="Caucasian")
EXAMPLES = {
    "Younger, planned visit": dict(age_num=45, admission_type="Elective", admission_source="Physician referral", payer="BC", diag="Diabetes"),
    "Older, emergency": dict(age_num=85, diag="Injury", prior_enc=1, number_inpatient=1, prior_los_mean=6),
    "Transferred from a facility": dict(age_num=75, admission_source="Transfer from facility"),
}


def main():
    failed = []

    def check(name, ok, detail=""):
        print(("PASS " if ok else "FAIL ") + name + (f"  ->  {detail}" if detail else ""))
        if not ok:
            failed.append(name)

    code, _ = call("/api/login", {"username": input("Your user name: "), "password": getpass.getpass("Password: ")})
    if code != 200:
        sys.exit("Could not sign in. Create your account in the website first.")
    CSRF["X-CSRF"] = call("/api/me")[1]["csrf"]
    code, page = call("/")
    check("Website opens", code == 200 and "Discharge Planning Desk" in page)
    for name, change in EXAMPLES.items():
        code, r = call("/api/predict", {"values": dict(BASE, **change)})
        check(f"Predict: {name}", code == 200 and 0 <= r["risk"] <= 1,
              ("95%+" if r["risk"] >= 0.95 else f"{r['risk']:.0%}") + "; reasons: " + "; ".join(x["text"] for x in r["reasons"][:3]))
    code, sample = call("/api/sample?n=300")
    code, board = call("/api/board", {"csv": sample["csv"]})
    check("Worklist: 300 patients scored and ranked", code == 200 and [x["rank"] for x in board["rows"]] == list(range(1, 301))
          and board["rows"][0]["risk"] >= board["rows"][-1]["risk"], f"top {board['rows'][0]['risk']:.0%}, last {board['rows'][-1]['risk']:.0%}")
    code, bad = call("/api/board", {"csv": "a,b\n1,2\n"})
    check("Wrong file gives a clear error", code == 400 and "missing" in bad["error"])
    for path in ("/api/results", "/api/compare", "/api/repro", "/api/ny"):
        code, _ = call(path)
        check(f"Results data {path}", code == 200)
    print("\nREADY TO PRESENT" if not failed else f"\n{len(failed)} CHECK(S) FAILED: {', '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

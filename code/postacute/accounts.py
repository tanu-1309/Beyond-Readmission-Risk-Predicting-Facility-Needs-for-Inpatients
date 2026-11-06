"""Staff accounts, login security and the shared care-plan store (SQLite).

Passwords are stored only as salted hashes. Every /api call needs a signed-in, active user; changes also need a CSRF token.
The database and the session key live in data/ and are never committed or packaged.
"""
import json
import re
import secrets
import sqlite3
import time
from datetime import timedelta
from pathlib import Path

from flask import Blueprint, current_app, g, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

bp = Blueprint("accounts", __name__)
DATA = Path(__file__).resolve().parent.parent.parent / "data"
SERVICES = {"case", "physio", "social", "diabetes", "cardio", "resp", "gastro", "ortho", "renal", "onco"}
ROLES = {"admin", "staff"}
MAX_TRIES, LOCK_SECONDS, MIN_PASSWORD = 5, 15 * 60, 10
OPEN_PATHS = {"/api/me", "/api/login", "/api/setup"}
_DUMMY = generate_password_hash(secrets.token_hex(16))   # so unknown user names take as long as wrong passwords

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY, pw TEXT NOT NULL, role TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1,
  version INTEGER NOT NULL DEFAULT 1, fails INTEGER NOT NULL DEFAULT 0, locked_until REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS plans(patient INTEGER PRIMARY KEY, body TEXT NOT NULL, by TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS appts(patient INTEGER NOT NULL, service TEXT NOT NULL, start TEXT NOT NULL, by TEXT NOT NULL,
  PRIMARY KEY(patient, service), UNIQUE(service, start), UNIQUE(patient, start));
CREATE TABLE IF NOT EXISTS saved(id INTEGER PRIMARY KEY AUTOINCREMENT, patient INTEGER UNIQUE, body TEXT NOT NULL, by TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS activity(at TEXT NOT NULL, username TEXT NOT NULL, action TEXT NOT NULL, patient INTEGER);
"""


def db():
    if "db" not in g:
        path = Path(current_app.config["DESK_DB"])
        path.parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(path, timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.executescript(SCHEMA)
    return g.db


def init_app(app, tls=False):
    DATA.mkdir(exist_ok=True)
    key = DATA / "secret.key"
    if not key.exists():
        key.write_text(secrets.token_hex(32), encoding="ascii")
    app.secret_key = key.read_text(encoding="ascii")
    app.config.update(DESK_DB=str(DATA / "desk.db"), AUTH_REQUIRED=True, SESSION_COOKIE_NAME="desk_session",
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict", SESSION_COOKIE_SECURE=tls,
                      PERMANENT_SESSION_LIFETIME=timedelta(minutes=30))
    app.register_blueprint(bp)
    app.before_request(guard)
    app.after_request(headers)
    app.teardown_appcontext(lambda _: g.pop("db").close() if "db" in g else None)


def err(message, code):
    return jsonify({"error": message}), code


def current_user():
    name = session.get("user")
    if not name:
        return None
    u = db().execute("SELECT * FROM users WHERE username=?", (name,)).fetchone()
    return u if u and u["active"] and u["version"] == session.get("version") else None


def guard():
    if not request.path.startswith("/api/") or not current_app.config["AUTH_REQUIRED"]:
        return None
    if request.path in OPEN_PATHS:
        return None
    g.user = current_user()
    if not g.user:
        return err("Please sign in.", 401)
    if request.method != "GET" and not secrets.compare_digest(request.headers.get("X-CSRF", ""), session.get("csrf", "-")):
        return err("Security check failed. Refresh the page.", 403)
    if request.path.startswith("/api/admin/") and g.user["role"] != "admin":
        return err("Administrators only.", 403)
    return None


def headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def log(action, patient=None, user=None):
    db().execute("INSERT INTO activity VALUES(?,?,?,?)", (time.strftime("%Y-%m-%d %H:%M:%S"), user or g.user["username"], action, patient))


def body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def has_users():
    return db().execute("SELECT 1 FROM users LIMIT 1").fetchone() is not None


def sign_in(u):
    session.clear()
    session.permanent = True
    session.update(user=u["username"], version=u["version"], csrf=secrets.token_hex(24))


def password_problem(password):
    if not isinstance(password, str) or len(password) < MIN_PASSWORD or len(password) > 128:
        return f"Use a password of at least {MIN_PASSWORD} characters."
    return None


def new_user(name, password, role):
    """Returns an error message, or None after creating the account."""
    name = str(name or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9._@+-]{3,64}", name):
        return "Use an email address or a name of 3 to 64 characters, with no spaces."
    problem = password_problem(password)
    if problem or role not in ROLES:
        return problem or "Unknown role."
    try:
        db().execute("INSERT INTO users(username, pw, role) VALUES(?,?,?)", (name, generate_password_hash(password), role))
    except sqlite3.IntegrityError:
        return "That user name already exists."
    return None


@bp.get("/api/me")
def me():
    u = current_user()
    if not u:
        return jsonify(user=None, setup=not has_users(), can_setup=request.remote_addr == "127.0.0.1")
    return jsonify(user=u["username"], role=u["role"], csrf=session["csrf"])


@bp.post("/api/setup")
def setup():
    """First run only, and only from the server computer itself: create the administrator."""
    if request.remote_addr != "127.0.0.1" or not request.is_json:
        return err("Set up the administrator on the server computer.", 403)
    db().execute("BEGIN IMMEDIATE")
    if has_users():
        db().rollback()
        return err("An administrator already exists.", 403)
    b = body()
    problem = new_user(b.get("username"), b.get("password"), "admin")
    if problem:
        db().rollback()
        return err(problem, 400)
    u = db().execute("SELECT * FROM users").fetchone()
    log("created the first administrator account", user=u["username"])
    db().commit()
    sign_in(u)
    return jsonify(ok=True)


@bp.post("/api/login")
def login():
    if not request.is_json:
        return err("Bad request.", 400)
    b = body()
    name, password = str(b.get("username", "")).strip().lower()[:64], str(b.get("password", ""))[:128]
    u = db().execute("SELECT * FROM users WHERE username=?", (name,)).fetchone()
    if u and u["locked_until"] > time.time():
        return err("Too many wrong attempts. Try again in 15 minutes.", 429)
    ok = check_password_hash(u["pw"] if u else _DUMMY, password)
    if not (u and ok and u["active"]):
        if u:
            fails = u["fails"] + 1
            locked = time.time() + LOCK_SECONDS if fails >= MAX_TRIES else 0
            db().execute("UPDATE users SET fails=?, locked_until=? WHERE username=?", (0 if locked else fails, locked, name))
            log("failed sign-in" + (" (account locked)" if locked else ""), user=name)
            db().commit()
        return err("Wrong user name or password.", 401)
    db().execute("UPDATE users SET fails=0, locked_until=0 WHERE username=?", (name,))
    log("signed in", user=name)
    db().commit()
    sign_in(u)
    return jsonify(ok=True)


@bp.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@bp.post("/api/password")
def change_password():
    b = body()
    if not check_password_hash(g.user["pw"], str(b.get("old", ""))):
        return err("Current password is wrong.", 400)
    problem = password_problem(b.get("new"))
    if problem:
        return err(problem, 400)
    db().execute("UPDATE users SET pw=?, version=version+1 WHERE username=?", (generate_password_hash(b["new"]), g.user["username"]))
    log("changed own password")
    db().commit()
    session["version"] = g.user["version"] + 1
    return jsonify(ok=True)


# ---------- shared care plans and appointments
@bp.get("/api/state")
def state():
    plans = {str(r["patient"]): dict(json.loads(r["body"]), by=r["by"]) for r in db().execute("SELECT * FROM plans")}
    appts = [dict(id=r["patient"], service=r["service"], start=r["start"], by=r["by"]) for r in db().execute("SELECT * FROM appts")]
    saved = [r["patient"] for r in db().execute("SELECT patient FROM saved ORDER BY id")]
    return jsonify(plans=plans, appts=appts, saved=saved)


def clean_plan(b):
    steps, note, how = b.get("steps"), b.get("note", ""), b.get("how") or {}
    if not (isinstance(steps, list) and len(steps) == 3 and all(isinstance(s, bool) for s in steps)):
        return None
    if not (isinstance(note, str) and len(note) <= 200 and isinstance(how, dict) and set(how) <= {"0", "1", "2"}):
        return None
    for v in how.values():
        if not (isinstance(v, dict) and isinstance(v.get("outcome"), str) and len(v["outcome"]) <= 80
                and re.fullmatch(r"[0-9T:.Z-]{10,30}", str(v.get("at", "")))):
            return None
    return dict(steps=steps, note=note, how={k: {"outcome": v["outcome"], "at": v["at"]} for k, v in how.items()})


@bp.put("/api/plan/<int:patient>")
def save_plan(patient):
    plan = clean_plan(body())
    if plan is None or patient > 10 ** 12:
        return err("That plan is not valid.", 400)
    db().execute("INSERT OR REPLACE INTO plans VALUES(?,?,?,?)", (patient, json.dumps(plan), g.user["username"], time.strftime("%Y-%m-%d %H:%M:%S")))
    log(f"updated care plan ({sum(plan['steps'])}/3 done)", patient)
    db().commit()
    return jsonify(ok=True)


@bp.post("/api/appts")
def add_appt():
    b = body()
    patient, service, start = b.get("id"), b.get("service"), str(b.get("start", ""))
    if not (isinstance(patient, int) and 0 < patient <= 10 ** 12 and service in SERVICES
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z", start)):
        return err("That booking is not valid.", 400)
    try:
        db().execute("INSERT INTO appts VALUES(?,?,?,?)", (patient, service, start, g.user["username"]))
    except sqlite3.IntegrityError:
        return err("That time was just taken. Choose another.", 409)
    log(f"booked {service}", patient)
    db().commit()
    return jsonify(ok=True)


@bp.delete("/api/appts/<int:patient>/<service>")
def cancel_appt(patient, service):
    db().execute("DELETE FROM appts WHERE patient=? AND service=?", (patient, service))
    log(f"cancelled {service[:20]}", patient)
    db().commit()
    return jsonify(ok=True)


# ---------- administration
@bp.get("/api/admin/users")
def users():
    rows = db().execute("SELECT username, role, active, locked_until FROM users ORDER BY username")
    acts = db().execute("SELECT * FROM activity ORDER BY rowid DESC LIMIT 100")
    return jsonify(users=[dict(username=r["username"], role=r["role"], active=bool(r["active"]), locked=r["locked_until"] > time.time()) for r in rows],
                   activity=[dict(a) for a in acts])


@bp.post("/api/admin/users")
def add_user():
    b = body()
    problem = new_user(b.get("username"), b.get("password"), b.get("role"))
    if problem:
        return err(problem, 400)
    log(f"added {b['role']} account {str(b['username']).strip().lower()}")
    db().commit()
    return jsonify(ok=True)


@bp.post("/api/admin/users/<name>")
def change_user(name):
    """Turn an account on or off, or set a new password (which also unlocks it and signs the person out)."""
    b = body()
    if not db().execute("SELECT 1 FROM users WHERE username=?", (name,)).fetchone():
        return err("No such account.", 404)
    if "active" in b:
        if name == g.user["username"]:
            return err("You cannot turn off your own account.", 400)
        db().execute("UPDATE users SET active=?, version=version+1 WHERE username=?", (int(bool(b["active"])), name))
        log(("enabled " if b["active"] else "disabled ") + "account " + name)
    elif "password" in b:
        problem = password_problem(b["password"])
        if problem:
            return err(problem, 400)
        db().execute("UPDATE users SET pw=?, version=version+1, fails=0, locked_until=0 WHERE username=?", (generate_password_hash(b["password"]), name))
        log("reset the password of " + name)
        if name == g.user["username"]:
            session["version"] = g.user["version"] + 1
    db().commit()
    return jsonify(ok=True)

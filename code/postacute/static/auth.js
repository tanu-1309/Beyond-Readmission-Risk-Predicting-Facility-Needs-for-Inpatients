"use strict";
// Sign-in, administrator page and syncing of the shared department data. Loaded last: it starts the app.
let ME = null;

const gate = $("#gate");
function showGate(me) {
  const setup = me.setup;
  gate.hidden = false; document.body.classList.add("locked");
  if (setup && !me.can_setup) { $("#gate-form").hidden = true; $("#gate-note").textContent = "The administrator account has not been set up yet. Do it on the server computer."; return; }
  $("#gate-title").textContent = setup ? "Create the administrator account" : "Staff sign in";
  $("#gate-note").textContent = setup ? "First run only. Choose a user name and a password of at least 10 characters." : "For staff of this department. Ask your administrator for an account.";
  $("#gate-btn").textContent = setup ? "Create account" : "Sign in";
  $("#again-field").hidden = !setup; $("#g-pass").autocomplete = setup ? "new-password" : "current-password";
  $("#gate-form").dataset.mode = setup ? "setup" : "login"; $("#g-user").focus();
}
$("#gate-form").onsubmit = async e => {
  e.preventDefault();
  const mode = e.target.dataset.mode, username = $("#g-user").value, password = $("#g-pass").value;
  if (mode === "setup" && password !== $("#g-again").value) return $("#gate-err").textContent = "The two passwords do not match.";
  try { await api("/api/" + mode, { username, password }); location.reload(); }
  catch (x) { $("#gate-err").textContent = x.message; $("#g-pass").value = ""; }
};

// on first set-up, say what is still missing while the password is typed
const hint = () => {
  if ($("#gate-form").dataset.mode !== "setup") return;
  const a = $("#g-pass").value, b = $("#g-again").value;
  $("#gate-err").textContent = !a ? "" : a.length < 10 ? `Password needs ${10 - a.length} more character${a.length === 9 ? "" : "s"}.` : b && a !== b ? "The two passwords do not match yet." : "";
};
$("#g-pass").addEventListener("input", hint); $("#g-again").addEventListener("input", hint);

// every request carries the security token; an expired session goes back to the sign-in screen
const rawFetch = window.fetch.bind(window);
window.fetch = async (url, opts = {}) => {
  if (ME && opts.method && opts.method !== "GET") opts.headers = Object.assign({ "X-CSRF": ME.csrf }, opts.headers);
  const r = await rawFetch(url, opts);
  if (ME && r.status === 401) location.reload();
  return r;
};
async function send(method, path, data) {
  const r = await fetch(path, { method, headers: { "Content-Type": "application/json" }, body: data ? JSON.stringify(data) : undefined });
  if (!r.ok) { let m = r.status; try { m = (await r.json()).error; } catch (e) { } throw new Error(m); }
  return r.json();
}

// ---------- shared data
let busy = 0, queue = Promise.resolve();
function push(task) {   // one change at a time, in order; reload the truth if the server refuses
  busy++;
  queue = queue.then(task).catch(e => { toast(e.message); }).finally(() => { if (!--busy) sync(); });
  return queue;
}
let seen = "";
async function sync() {
  if (busy) return;
  const data = await api("/api/state"), text = JSON.stringify(data);
  if (busy || text === seen) return;
  seen = text;
  Object.keys(PLAN).forEach(k => delete PLAN[k]); Object.assign(PLAN, data.plans); APPTS = data.appts;
  if (!S.rows.length) return;
  if (String(data.saved) !== String(S.saved.map(r => r.encounter_id))) await loadSaved();
  render();
  const r = !$("#drawer").hidden && drawerRow();
  if (r && !$("#drawer").contains(document.activeElement)) { renderSteps(r); $("#note").value = planOf(r).note; }
}

// ---------- administrator page
async function loadAdmin() {
  const d = await api("/api/admin/users");
  $("#t-users").innerHTML = "<thead><tr><th>User</th><th>Role</th><th>Status</th><th></th></tr></thead><tbody>" + d.users.map(u => `<tr><td>${esc(u.username)}</td><td>${u.role}</td>
    <td><span class="tag ${!u.active ? "hot" : u.locked ? "mid" : "ok"}">${!u.active ? "Off" : u.locked ? "Locked" : "Active"}</span></td>
    <td class="row-actions"><button class="btn ghost sm" data-reset="${esc(u.username)}">New password</button>${u.username === ME.user ? "" : `<button class="btn ghost sm" data-toggle="${esc(u.username)}" data-on="${u.active ? "" : "1"}">${u.active ? "Turn off" : "Turn on"}</button>`}</td></tr>`).join("") + "</tbody>";
  $("#t-activity").innerHTML = "<thead><tr><th>When</th><th>Who</th><th>What</th><th>Patient</th></tr></thead><tbody>" + d.activity.map(a => `<tr><td>${esc(a.at)}</td><td>${esc(a.username)}</td><td>${esc(a.action)}</td><td>${a.patient || ""}</td></tr>`).join("") + "</tbody>";
}
const adminDo = async (task, done) => { try { await task(); toast(done); await loadAdmin(); return true; } catch (e) { toast(e.message); return false; } };
$("#add-user").onsubmit = async e => {
  e.preventDefault();
  if (await adminDo(() => send("POST", "/api/admin/users", { username: $("#n-user").value, password: $("#n-pass").value, role: $("#n-role").value }), "Account created")) e.target.reset();
};
let target = null;
$("#t-users").onclick = e => {
  const t = e.target.closest("[data-toggle]"), p = e.target.closest("[data-reset]");
  if (t) return adminDo(() => send("POST", "/api/admin/users/" + t.dataset.toggle, { active: !!t.dataset.on }), "Account updated");
  if (p) openPassword(p.dataset.reset);
};
function openPassword(name) {   // name = another account (administrator), or null = my own password
  target = name; $("#pw").hidden = false;
  $("#pw-title").textContent = name ? "New password for " + name : "Change my password";
  $("#old-field").hidden = !!name; $("#pw-form").reset(); $("#pw-err").textContent = ""; $(name ? "#p-new" : "#p-old").focus();
}
$("#pw-cancel").onclick = () => $("#pw").hidden = true;
$("#pw-form").onsubmit = async e => {
  e.preventDefault();
  try {
    if (target) await send("POST", "/api/admin/users/" + target, { password: $("#p-new").value });
    else await send("POST", "/api/password", { old: $("#p-old").value, new: $("#p-new").value });
    $("#pw").hidden = true; toast("Password changed");
  } catch (x) { $("#pw-err").textContent = x.message; }
};

// ---------- start
(async () => {
  ["dpd-plan", "dpd-appts"].forEach(k => { try { localStorage.removeItem(k); } catch (e) { } });   // older browser-only copies
  const me = await api("/api/me");
  if (!me.user) return showGate(me);
  ME = me;
  $("#user").hidden = false; $("#user-name").textContent = me.user;
  $("#out-btn").onclick = async () => { await send("POST", "/api/logout"); location.reload(); };
  $("#pw-btn").onclick = () => openPassword(null);
  if (me.role === "admin") { $('#nav [data-tab="admin"]').hidden = false; loaders.admin = loadAdmin; }
  await sync();
  const tab = QS.get("tab"); openTab(loaders[tab] ? tab : "home");
  setInterval(() => { if (!document.hidden) sync().catch(() => { }); }, 8000);
})();

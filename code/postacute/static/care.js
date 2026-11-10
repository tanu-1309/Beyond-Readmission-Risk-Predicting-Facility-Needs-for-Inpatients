"use strict";
// Home dashboard, appointment booking, patient plan and referral sheets. Loaded after app.js and shares its helpers.
// Appointments are a DEMONSTRATION: kept in this browser only, with made-up free times. No real doctor receives them.

const SERVICES = {
  case: ["Case manager", "Starts planning where the patient goes after hospital"],
  physio: ["Physiotherapist / occupational therapist", "Checks walking, washing, dressing and stairs"],
  social: ["Social worker", "Checks help at home, family support and money worries"],
  diabetes: ["Diabetes specialist", "Reviews blood sugar and diabetes medicines"],
  cardio: ["Cardiologist (heart)", "Heart and circulation review"], resp: ["Respiratory doctor (lungs)", "Breathing review"],
  gastro: ["Gastroenterologist (digestion)", "Stomach and bowel review"], ortho: ["Orthopaedic doctor (bones)", "Injury, bone and joint review"],
  renal: ["Kidney / urology doctor", "Kidney and bladder review"], onco: ["Cancer doctor", "Cancer care review"]
};
const BY_DIAG = { Circulatory: "cardio", Respiratory: "resp", Digestive: "gastro", Injury: "ortho", Musculoskeletal: "ortho", Genitourinary: "renal", Neoplasms: "onco" };
const HOURS = [9, 10, 11, 13, 14, 15, 16], RESERVED = [11, 15];   // reserved times are kept for high-chance patients

let APPTS = [];   // shared by the department; kept on the server
const byId = id => S.rows.find(r => String(r.encounter_id) === String(id));
const apptsOf = r => APPTS.filter(a => String(a.id) === String(r.encounter_id)).sort((a, b) => a.start.localeCompare(b.start));
const high = r => r.risk >= 2 * S.cmp.base;

// Which people this patient should see. Plain, visible rules; not part of the machine-learning model.
function recommend(r) {
  const out = [], add = (k, why) => { if (!out.some(x => x.k === k)) out.push({ k, why }); };
  if (high(r)) { add("case", "High chance of needing a facility"); add("physio", "Assess mobility early"); }
  else if (r.risk >= S.cmp.base) add("social", "Above-average chance: check home support");
  add("diabetes", "Every diabetic inpatient");
  if (r.diag === "Injury") add("physio", "Admitted with an injury");
  if (BY_DIAG[r.diag]) add(BY_DIAG[r.diag], "Admitted with a " + r.diag.toLowerCase() + " problem");
  return out;
}

const taken = (k, d) => [...(k + d.toDateString() + d.getHours())].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 997, 7) % 3 === 0;   // pretend diary
function slots(r, k, n = 8) {
  const out = [], now = new Date();
  for (let day = 0; day < 7 && out.length < n; day++) for (const h of HOURS) {
    const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() + day, h), iso = d.toISOString();
    if (d <= now || taken(k, d) || (RESERVED.includes(h) && !high(r))) continue;
    if (APPTS.some(a => a.start === iso && (a.service === k || String(a.id) === String(r.encounter_id)))) continue;
    out.push(d); if (out.length === n) break;
  }
  return out;
}
const when = d => { d = new Date(d); const days = Math.round((new Date(d).setHours(0, 0, 0, 0) - new Date().setHours(0, 0, 0, 0)) / 864e5);
  return (days === 0 ? "Today" : days === 1 ? "Tomorrow" : d.toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" })) + " at " + d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" }); };

function toast(text) { const t = $("#toast"); t.textContent = text; t.classList.add("show"); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove("show"), 3500); }
function book(r, k, date) {
  if (apptsOf(r).some(a => a.service === k)) return false;
  const a = { id: r.encounter_id, service: k, start: date.toISOString() }; APPTS.push(a); push(() => send("POST", "/api/appts", a)); return true;
}
function bookAll(r) {
  let n = 0; recommend(r).forEach(x => { const s = slots(r, x.k, 1)[0]; if (s && book(r, x.k, s)) n++; });
  toast(n ? `${n} appointment${n > 1 ? "s" : ""} booked at the earliest free times (demo)` : "Nothing new to book"); refreshCare();
}

// ---------- early steps: arrange (book), verify (record what happened), done
const FLOW = [
  { k: "case", ok: ["Case manager accepted the referral", "Patient already has a case manager", "Not needed for this patient"] },
  { k: "physio", ok: ["Therapy assessment completed", "Assessment was already done", "Not needed for this patient"] },
  { k: "social", ok: ["Family or carer confirmed they can help", "No help at home: social worker told", "Not needed for this patient"] }];
function stepAppt(r, i) { return apptsOf(r).find(a => a.service === FLOW[i].k); }
function setStep(r, i, done, outcome) {
  const p = planOf(r), steps = [...p.steps], how = Object.assign({}, p.how);
  steps[i] = done; if (done) how[i] = { outcome, at: new Date().toISOString() }; else delete how[i];
  PLAN[r.encounter_id] = Object.assign({}, p, { steps, how }); keep(r.encounter_id);
}
function arrange(r, i) { const s = slots(r, FLOW[i].k, 1)[0]; return !!s && book(r, FLOW[i].k, s); }
function renderSteps(r) {
  const box = $("#flow"); if (!box) return;
  const p = planOf(r), waiting = FLOW.filter((_, i) => !p.steps[i] && !stepAppt(r, i)).length;
  box.innerHTML = (waiting > 1 ? `<button class="btn sm" type="button" data-arrange="all">Arrange all ${waiting}</button>` : "") + STEPS.map((name, i) => {
    const a = stepAppt(r, i), h = (p.how || {})[i], done = p.steps[i], who = SERVICES[FLOW[i].k][0];
    const status = done ? ["ok", "✓ Done"] : a ? ["mid", "Booked, check it"] : ["hot", "Not started"];
    const body = done ? `<p>${esc(h ? h.outcome : "Marked done")}${h ? " · checked " + when(h.at) : ""}</p><button class="btn ghost sm" type="button" data-undo="${i}">Undo</button>`
      : `<p>${a ? `${who}: <b>${when(a.start)}</b> (demo booking)` : `Books the earliest free time with: ${who}.`}</p>
        ${a ? "" : `<button class="btn sm" type="button" data-arrange="${i}">Arrange now</button>`}
        <details ${a ? "open" : ""}><summary>${a ? "Check and finish" : "Already handled?"}</summary><label for="v-${i}">What happened?</label>
        <select id="v-${i}"><option value="">Choose one…</option>${FLOW[i].ok.map(o => `<option>${o}</option>`).join("")}</select>
        <button class="btn sm" type="button" data-verify="${i}">Confirm done</button></details>`;
    return `<section class="step ${done ? "done" : ""}"><div class="step-h"><b>${name}</b><span class="tag ${status[0]}">${status[1]}</span></div>${body}</section>`;
  }).join("");
}
const drawerRow = () => S.rows.find(r => String(r.encounter_id) === ($("#dr h3") || {}).textContent?.replace("Patient ", ""));
$("#dr").addEventListener("click", e => {
  const b = e.target.closest("[data-arrange], [data-verify], [data-undo]"), r = b && drawerRow(); if (!r) return;
  if (b.dataset.arrange) {
    const which = b.dataset.arrange === "all" ? FLOW.map((_, i) => i).filter(i => !planOf(r).steps[i] && !stepAppt(r, i)) : [+b.dataset.arrange];
    const n = which.filter(i => arrange(r, i)).length;
    toast(n ? `${n} booked (demo). Now check it happens.` : "No free time found");
  } else if (b.dataset.verify) {
    const i = +b.dataset.verify, v = $("#v-" + i).value;
    if (!v) { toast("Choose what happened first"); return $("#v-" + i).focus(); }
    setStep(r, i, true, v); toast("Checked and marked done");
  } else setStep(r, +b.dataset.undo, false);
  render(); renderSteps(r); $("#drawer .x").focus({ preventScroll: true });
});

// ---------- shared data
function ensureBoard() {
  if (S.rows.length) return Promise.resolve();
  return S.loading || (S.loading = (async () => { S.cmp = await get("/api/compare"); await score((await api("/api/sample?n=300")).csv); })().finally(() => S.loading = null));
}

// ---------- home dashboard
function renderHome() {
  if (!S.rows.length) return;
  const t = todays(), open = t.filter(r => state(r) !== "done"), waiting = t.filter(r => high(r) && !apptsOf(r).length), upcoming = APPTS.filter(a => new Date(a.start) > new Date()).sort((a, b) => a.start.localeCompare(b.start));
  const tile = (v, label, go, cls = "") => `<button class="stat tile ${cls}" data-go="${go}"><b>${v}</b><span>${label}</span></button>`;
  $("#home-stats").innerHTML = tile(t.length, "priority patients today", "list") + tile(`${t.length - open.length}/${t.length}`, "discharge plans arranged", "list") +
    tile(waiting.length, "high-chance patients with no appointment", "appts", waiting.length ? "warn" : "") + tile(upcoming.length, "appointments coming up", "appts");
  $("#home-next").innerHTML = open.slice(0, 5).map(r => `<li><div><b>Patient ${r.encounter_id}</b><small>${esc(ageText(r.age))} · ${esc((r.reasons.find(x => x.effect > 0) || r.reasons[0]).text)}</small></div>
    <span class="tag ${high(r) ? "hot" : "mid"}">${chance(r.risk)}</span><span class="row-actions"><button class="btn ghost sm" data-open="${r.row}">Open</button><button class="btn sm" data-book="${r.encounter_id}">${apptsOf(r).length ? "Appointments" : "Book"}</button></span></li>`).join("") || "<li>All priority patients are arranged.</li>";
  $("#home-appts").innerHTML = upcoming.slice(0, 5).map(a => `<li><div><b>${when(a.start)}</b><small>${SERVICES[a.service][0]} · patient ${a.id}</small></div><button class="btn ghost sm" data-book="${a.id}">View</button></li>`).join("") || '<li><div><b>Nothing booked yet</b><small>Use “Book” next to a patient.</small></div></li>';
}

// ---------- appointments page
let current = null;
function renderAppts() {
  if (!S.rows.length) return;
  const list = [...todays()]; APPTS.forEach(a => { const r = byId(a.id); if (r && !list.includes(r)) list.push(r); });
  if (current && !list.includes(current)) list.push(current);
  current = current || list[0];
  $("#who").innerHTML = list.sort((a, b) => a.rank - b.rank).map(r => `<option value="${r.encounter_id}" ${r === current ? "selected" : ""}>Patient ${r.encounter_id} · ${chance(r.risk)} · ${apptsOf(r).length} booked</option>`).join("");
  const booked = apptsOf(current);
  $("#who-info").innerHTML = `<span class="tag ${high(current) ? "hot" : "mid"}">${high(current) ? "High priority: can use reserved times" : "Standard priority"}</span> <span class="cap">${esc(ageText(current.age))} · ${esc(current.gender)} · ${esc(current.admission)} admission</span>`;
  $("#rec").innerHTML = recommend(current).map(x => {
    const b = booked.find(a => a.service === x.k), free = b ? [] : slots(current, x.k);
    return `<div class="card svc ${b ? "isbooked" : ""}"><h3>${SERVICES[x.k][0]}</h3><p class="cap">${SERVICES[x.k][1]}</p><p class="why-line">Suggested because: ${esc(x.why)}</p>
      ${b ? `<p class="booked">✓ ${when(b.start)}</p><button class="btn ghost sm" data-cancel="${x.k}">Cancel</button>`
        : free.length ? `<label class="sr" for="s-${x.k}">Time for ${SERVICES[x.k][0]}</label><select id="s-${x.k}">${free.map(d => `<option value="${d.toISOString()}">${when(d)}</option>`).join("")}</select><button class="btn sm" data-slot="${x.k}">Book</button>` : '<p class="cap">No free time in the next 7 days.</p>'}</div>`;
  }).join("");
  const all = APPTS.slice().sort((a, b) => a.start.localeCompare(b.start));
  $("#all-appts").innerHTML = "<thead><tr><th>When</th><th>With</th><th>Patient</th></tr></thead><tbody>" + (all.map(a => `<tr><td>${when(a.start)}</td><td>${SERVICES[a.service][0]}</td><td>${a.id}</td></tr>`).join("") || '<tr><td colspan="3">No appointments yet.</td></tr>') + "</tbody>";
}
function refreshCare() { renderHome(); renderAppts(); }
function showBooking(id) { current = byId(id) || current; $("#drawer").hidden = true; openTab("appts"); renderAppts(); }

// ---------- sheets: patient plan (plain words) and referral summary (staff)
const apptList = r => apptsOf(r).map(a => `<li><b>${when(a.start)}</b>: ${SERVICES[a.service][0]}. ${SERVICES[a.service][1]}.</li>`).join("") || "<li>No appointment is booked yet. Ask your nurse.</li>";
function patientSheet(r) {
  const p = planOf(r);
  return `<h2>Your plan for going home</h2><p>Patient number ${r.encounter_id}. We start planning early so that you do not wait at the end of your stay.</p>
    <h3>Your appointments</h3><ul>${apptList(r)}</ul>
    <h3>What the team is arranging</h3><ul>${STEPS.map((s, i) => `<li>${p.steps[i] ? "✓ Done: " : stepAppt(r, i) ? "Booked: " : "To do: "}${s}</li>`).join("")}</ul>
    <h3>Questions you can ask</h3><ul><li>Where will I go after hospital?</li><li>Who will help me at home?</li><li>Which medicines will I take, and when?</li><li>What should my blood sugar be?</li></ul>
    <h3>Do not wait for an appointment</h3><p>Tell a nurse at once, or call emergency services, if you have chest pain, trouble breathing, confusion, fainting, a sudden weakness, or feel shaky and sweaty from low blood sugar.</p>`;
}
function referralSheet(r) {
  const p = planOf(r);
  return `<h2>Referral summary</h2><p>Patient ${r.encounter_id} · ${esc(ageText(r.age))} · ${esc(r.gender)} · ${esc(r.admission)} admission · arrived from: ${esc(r.source)} · diagnosis group: ${esc(r.diag)}</p>
    <p><b>Model estimate:</b> ${chance(r.risk)} chance of needing a facility (average ${pc(S.cmp.base)}). Research demonstration, not clinical advice.</p>
    <h3>Main reasons</h3><ul>${r.reasons.map(x => `<li>${esc(x.text)} (${x.effect > 0 ? "raises" : "lowers"})</li>`).join("")}</ul>
    <h3>Early steps</h3><ul>${STEPS.map((s, i) => `<li>${p.steps[i] ? "☑" : "☐"} ${s}${(p.how || {})[i] ? ": " + esc(p.how[i].outcome) : stepAppt(r, i) ? " (booked, not yet checked)" : ""}</li>`).join("")}</ul>
    <h3>Appointments</h3><ul>${apptList(r)}</ul>${p.note ? `<h3>Note</h3><p>${esc(p.note)}</p>` : ""}`;
}
let docBack = null;
function openDoc(html) { docBack = document.activeElement; $("#doc-body").innerHTML = html; $("#doc").hidden = false; $("#doc-close").focus(); }
function closeDoc() { $("#doc").hidden = true; window.speechSynthesis && speechSynthesis.cancel(); if (docBack && docBack.focus) docBack.focus(); }
$("#doc-close").onclick = closeDoc;
$("#doc-print").onclick = () => { $("#sheet").innerHTML = $("#doc-body").innerHTML; document.body.classList.add("printing"); window.print(); };
window.addEventListener("afterprint", () => document.body.classList.remove("printing"));
$("#doc-read").onclick = () => { if (!window.speechSynthesis) return toast("Read aloud is not available in this browser"); if (speechSynthesis.speaking) return speechSynthesis.cancel(); speechSynthesis.speak(new SpeechSynthesisUtterance($("#doc-body").innerText)); };

// ---------- events
document.addEventListener("click", e => {
  const el = s => e.target.closest(s);
  if (el("[data-book]")) return showBooking(el("[data-book]").dataset.book);
  if (el("[data-slot]")) { const k = el("[data-slot]").dataset.slot; if (book(current, k, new Date($("#s-" + k).value))) toast("Booked (demo): " + SERVICES[k][0]); return refreshCare(); }
  if (el("[data-cancel]")) { const k = el("[data-cancel]").dataset.cancel; APPTS = APPTS.filter(a => !(String(a.id) === String(current.encounter_id) && a.service === k)); push(() => send("DELETE", "/api/appts/" + current.encounter_id + "/" + k)); toast("Appointment cancelled"); return refreshCare(); }
  if (el("#book-all")) return bookAll(current);
  if (el("#sheet-patient")) return openDoc(patientSheet(current));
  if (el("#sheet-referral")) return openDoc(referralSheet(current));
});
document.addEventListener("keydown", e => { if (e.key === "Escape" && !$("#doc").hidden) closeDoc(); });
$("#who").onchange = e => { current = byId(e.target.value); renderAppts(); };

// text size: normal, large, extra large
const SIZES = [1, 1.15, 1.3];
let size = 0; try { size = +localStorage.getItem("dpd-size") || 0; } catch (e) { }
const applySize = () => { document.documentElement.style.zoom = SIZES[size]; $("#size").setAttribute("aria-label", "Text size: " + ["normal", "large", "extra large"][size] + ". Press to change."); };
$("#size").onclick = () => { size = (size + 1) % SIZES.length; try { localStorage.setItem("dpd-size", size); } catch (e) { } applySize(); toast("Text size: " + ["normal", "large", "extra large"][size]); };
applySize();

loaders.home = () => ensureBoard().then(renderHome);
loaders.appts = () => ensureBoard().then(renderAppts);

"use strict";
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const pc = x => Math.round(100 * x) + "%", f3 = x => (+x).toFixed(3), i100 = x => Math.round(100 * x);
const chance = x => x >= 0.95 ? "95%+" : pc(x);
const esc = t => String(t).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const QS = new URLSearchParams(location.search);
async function api(path, body) {
  const r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : undefined);
  const t = await r.text(); if (!r.ok) { let m = t; try { m = JSON.parse(t).error; } catch (e) { } throw new Error(m || r.status); }
  return JSON.parse(t);
}
const memo = {}; const get = p => memo[p] || (memo[p] = api(p).catch(e => { delete memo[p]; throw e; }));

const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const paint = () => { Chart.defaults.color = css("--muted"); Chart.defaults.borderColor = css("--line"); const dark = document.documentElement.dataset.theme === "dark";
  const b = $("#theme"); b.textContent = dark ? "☀ Light" : "☾ Dark"; b.setAttribute("aria-label", "Switch to " + (dark ? "light" : "dark") + " theme"); };
Chart.defaults.font.family = '"Segoe UI",system-ui,sans-serif'; Chart.defaults.maintainAspectRatio = false; paint();
if (QS.get("anim") === "0") Chart.defaults.animation = false;
const charts = {}; const chart = (id, cfg) => { if (charts[id]) charts[id].destroy(); charts[id] = new Chart($("#" + id), cfg); };
const table = (el, head, rows) => { el.innerHTML = "<thead><tr>" + head.map((h, i) => `<th class="${i ? "num" : ""}">${h}</th>`).join("") + "</tr></thead><tbody>" + rows.map(r => "<tr>" + r.map((c, i) => `<td class="${i ? "num" : ""}">${c}</td>`).join("") + "</tr>").join("") + "</tbody>"; };
const stat = (v, l) => `<div class="stat"><b>${v}</b><span>${l}</span></div>`;
const level = (p, base) => p >= 2 * base ? ["High chance", "hot", "#c4502f", "Refer to case management today and ask for a therapy assessment."]
  : p >= base ? ["Above average", "mid", "#d99a14", "Check home support with the family in the first 24 hours."]
    : ["Below average", "ok", "#1f7a5c", "Standard planning. Review again if the condition changes."];
const share = (curve, s) => curve[Math.max(0, Math.min(59, Math.round(s * 100) - 1))];

// ---------- navigation
const loaders = { predict: loadPredict, list: loadList, results: () => openSub(QS.get("sub") || "perf") }, loaded = {};
function openTab(t) {
  $$("#nav button").forEach(b => { const on = b.dataset.tab === t; b.classList.toggle("on", on); on ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current"); });
  $$(".page").forEach(p => p.classList.toggle("on", p.id === t)); window.scrollTo({ top: 0 });
  if (!loaded[t]) { loaded[t] = true; loaders[t](); }
}
$("#nav").onclick = e => { const b = e.target.closest("button"); if (b) openTab(b.dataset.tab); };
document.addEventListener("click", e => { const g = e.target.closest("[data-go]"); if (g) { e.preventDefault(); openTab(g.dataset.go); } });

// ---------- predict
const NAMES = {
  payer: { MC: "Medicare", MD: "Medicaid", HM: "HMO", SP: "Self-pay", BC: "Blue Cross", CP: "Commercial", UN: "Unknown", OG: "Government", PO: "POS", CH: "Champus", WC: "Workers' compensation", OT: "Other", MP: "Managed care", SI: "State insurance", DM: "Disability", CM: "Medicare supplement" },
  race: { AfricanAmerican: "African American", Unknown: "Not recorded" }
};
const nice = (k, o) => (NAMES[k] && NAMES[k][o]) || (k === "spec" ? o.replace(/([a-z])([A-Z])/g, "$1 $2").replace(/\//g, " / ") : o);
const BASE_FORM = { age_num: 75, number_inpatient: 0, number_emergency: 0, number_outpatient: 0, prior_enc: 0, prior_los_mean: -1, admission_type: "Emergency", admission_source: "Emergency room", payer: "MC", spec: "InternalMedicine", diag: "Circulatory", gender: "Female", race: "Caucasian" };
const EXAMPLES = {
  "Younger, planned visit": { age_num: 45, admission_type: "Elective", admission_source: "Physician referral", payer: "BC", diag: "Diabetes" },
  "Older, emergency": { age_num: 85, diag: "Injury", prior_enc: 1, number_inpatient: 1, prior_los_mean: 6 },
  "Transferred from a facility": { age_num: 75, admission_source: "Transfer from facility" }
};
const MAIN = ["age_num", "admission_source", "diag", "payer", "prior_enc"];
let FIELDS = {}, timer = null, seq = 0;
async function loadPredict() {
  const s = await get("/api/schema");
  s.numeric.forEach(n => FIELDS[n.key] = Object.assign({ type: "range" }, n));
  Object.entries(s.categorical).forEach(([k, c]) => FIELDS[k] = { type: "select", key: k, label: c.label, options: c.options });
  const LABEL = { age_num: "Age", admission_source: "How did the patient arrive?", diag: "Main diagnosis", payer: "Insurance", prior_enc: "Earlier hospital stays (any hospital, if known)" };
  const field = k => { const f = FIELDS[k], label = LABEL[k] || f.label;
    return `<div class="field"><label for="f-${k}">${label}</label>` + (f.type === "range" ? `<div class="rng"><input type="range" id="f-${k}" data-k="${k}" min="${f.min}" max="${f.max}" step="${k === "age_num" ? 5 : f.step}"><output></output></div>`
      : `<select id="f-${k}" data-k="${k}">${f.options.map(o => `<option value="${esc(o)}">${esc(nice(k, o))}</option>`).join("")}</select>`) + "</div>"; };
  $("#form").innerHTML = MAIN.map(field).join("") + `<details class="more"><summary>More details (optional)</summary><div class="grid">${Object.keys(FIELDS).filter(k => !MAIN.includes(k)).map(field).join("")}</div></details>`;
  $("#examples").insertAdjacentHTML("beforeend", Object.keys(EXAMPLES).map(n => `<button type="button" class="chip">${n}</button>`).join(""));
  $("#examples").onclick = e => { const b = e.target.closest(".chip"); if (b) { $("#find-msg").textContent = ""; fill(EXAMPLES[b.textContent]); } };
  $("#find").onsubmit = findPatient;
  $("#out").onclick = e => { if (e.target.id === "save-list") saveToList(e.target); };
  setupFilters();
  $("#form").oninput = () => { $("#find-msg").textContent = ""; outputs(); clearTimeout(timer); timer = setTimeout(estimate, 150); };
  fill(Object.values(EXAMPLES)[+QS.get("example") - 1] || {});
}
function fill(values) { const v = Object.assign({}, BASE_FORM, values); $$("#form [data-k]").forEach(e => e.value = v[e.dataset.k]); outputs(); estimate(); }
function outputs() { $$("#form input[type=range]").forEach(e => e.nextElementSibling.textContent = e.value === "-1" ? "none" : e.value); }
function show(r, who) {
    const [name, cls, colour, next] = level(r.risk, r.base_rate);
    $("#out").innerHTML = (who ? `<h3>${who}</h3>` : "") + `<span class="tag ${cls}">${name}</span><div class="big" style="color:${colour}">${chance(r.risk)}</div><div>chance of needing a facility</div>
      <div class="meter"><i style="width:${Math.max(2, Math.min(100, r.risk * 100))}%;background:${colour}"></i><u style="left:${r.base_rate * 100}%"></u></div>
      <div class="scale"><span>0%</span><span>line = average patient ${pc(r.base_rate)}</span><span>100%</span></div>
      <h3 style="margin-top:20px">Why</h3><ul class="why">${r.reasons.filter(x => !/^0 earlier/.test(x.text)).slice(0, 3).map(x => `<li><span>${esc(x.text)}</span><em class="${x.effect > 0 ? "up" : "dn"}">${x.effect > 0 ? "↑ raises" : "↓ lowers"}</em></li>`).join("")}</ul>
      <div class="next"><b>Suggested next step:</b> ${next}</div>
      <p><button type="button" class="btn" id="save-list">Save to worklist</button> <span id="save-msg" role="status"></span></p>`;
    foundNo = who ? r.encounter_id : null;
}
// ---------- add the patient on screen to the shared worklist
let foundNo = null;
async function saveToList(button) {
  const msg = $("#save-msg"), values = {}; $$("#form [data-k]").forEach(e => values[e.dataset.k] = e.value);
  button.disabled = true; msg.textContent = "Saving…";
  try {
    await ensureBoard();
    let number = foundNo;
    if (!(number && S.rows.some(r => r.encounter_id === number))) number = (await api("/api/saved", number ? { number } : { values })).number;
    await loadSaved();
    const r = S.rows.find(x => x.encounter_id === number);
    msg.textContent = `On the worklist as patient ${number}, rank ${r.rank} of ${S.rows.length}.`;
  } catch (e) { msg.textContent = e.message; button.disabled = false; }
}
function merge() {   // today's list plus the patients staff added, highest chance first
  const added = new Set(S.saved.map(r => r.encounter_id));
  S.rows = S.base.filter(r => !added.has(r.encounter_id)).concat(S.saved).sort((a, b) => b.risk - a.risk);
  S.rows.forEach((r, i) => r.rank = i + 1);
}
async function loadSaved() {
  S.saved = (await api("/api/saved")).rows;
  if (S.base.length) { merge(); render(); }
}
// filters over the current patient list (today's list, or an uploaded one)
let baseRate = 0.22, shownMax = 8;
const FL = ["level", "age", "source", "diag"];
async function setupFilters() {
  $("#fl-count").textContent = "Loading today's list…";
  try { baseRate = (await get("/api/info")).base_rate; await ensureBoard(); }
  catch (e) { $("#fl-count").textContent = e.message; return; }
  ["source", "diag"].forEach(k => $("#fl-" + k).insertAdjacentHTML("beforeend", [...new Set(S.rows.map(r => r[k]))].sort().map(v => `<option>${esc(v)}</option>`).join("")));
  FL.forEach(k => $("#fl-" + k).onchange = () => { shownMax = 8; filterList(); });
  $("#find-no").addEventListener("input", () => { shownMax = 8; filterList(); });
  $("#fl-clear").onclick = () => { FL.forEach(k => $("#fl-" + k).value = ""); $("#find-no").value = ""; $("#find-msg").textContent = ""; shownMax = 8; filterList(); };
  $("#fl-list").onclick = e => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.more) { shownMax += 20; filterList(); return; }
    $("#find-no").value = b.dataset.no; $("#find").requestSubmit(); $("#out").scrollIntoView({ block: "nearest" });
  };
  filterList();
}
function filterList() {
  const [lv, age, source, diag] = FL.map(k => $("#fl-" + k).value), no = $("#find-no").value.trim();
  // a complete number that is already found should not shrink the list
  const typed = S.rows.some(r => String(r.encounter_id) === no) ? "" : no;
  if (!lv && !age && !source && !diag && !typed) { $("#fl-count").textContent = "Choose a filter, or type part of a number."; $("#fl-list").innerHTML = ""; return; }
  const [lo, hi] = age ? age.split("-").map(Number) : [0, 200];
  const hits = S.rows.filter(r => {
    const start = +r.age.match(/\d+/)[0];
    return (!lv || level(r.risk, baseRate)[1] === lv) && start >= lo && start <= hi && (!source || r.source === source) && (!diag || r.diag === diag) && (!typed || String(r.encounter_id).includes(typed));
  });
  $("#fl-count").textContent = `${hits.length} of ${S.rows.length} patients match, highest chance first.`;
  $("#fl-list").innerHTML = hits.slice(0, shownMax).map(r => `<li><button type="button" data-no="${r.encounter_id}"><b>Patient ${r.encounter_id}</b><span>${esc(ageText(r.age))} · ${esc(r.source)} · ${esc(r.diag)}</span><em>${chance(r.risk)}</em></button></li>`).join("")
    + (hits.length > shownMax ? `<li><button type="button" class="more-hits" data-more="1">Show more</button></li>` : "");
}
async function findPatient(e) {
  e.preventDefault();
  const no = $("#find-no").value.trim(), msg = $("#find-msg");
  if (!/^\d{1,12}$/.test(no)) { msg.textContent = "Type the number using digits only."; return; }
  clearTimeout(timer); const mine = ++seq; msg.textContent = "Searching…";
  try {
    const r = await get("/api/patient/" + no); if (mine !== seq) return;
    $$("#form [data-k]").forEach(x => { if (r.values[x.dataset.k] !== undefined) x.value = r.values[x.dataset.k]; }); outputs();
    show(r, `Patient ${r.encounter_id}`);
    msg.textContent = "Record found. The form shows this patient's details.";
  } catch (err) { if (mine === seq) msg.textContent = err.message; }
}
async function estimate() {
  const values = {}; $$("#form [data-k]").forEach(e => values[e.dataset.k] = e.value); const mine = ++seq;
  try {
    const r = await api("/api/predict", { values }); if (mine !== seq) return;
    show(r);
  } catch (e) { $("#out").innerHTML = `<div class="err">${esc(e.message)}</div>`; }
}

// ---------- worklist
const S = { rows: [], base: [], saved: [], cmp: null, q: "", limit: 25, filter: "all" };
// ----- care plan: which early steps are done for each patient (kept only in this browser)
const STEPS = ["Refer to case management", "Ask for a therapy assessment", "Confirm home and family support"];
const PLAN = {};   // shared by the department; kept on the server
const keep = id => { const { steps, note, how } = PLAN[id], copy = { steps, note, how: how || {} }; push(() => send("PUT", "/api/plan/" + id, copy)); };
const planOf = r => PLAN[r.encounter_id] || { steps: [false, false, false], note: "" };
const count = r => planOf(r).steps.filter(Boolean).length;
const state = r => count(r) === STEPS.length ? "done" : count(r) || planOf(r).note || STEPS.some((_, i) => stepAppt(r, i)) ? "doing" : "todo";
const badge = (r, n) => state(r) === "done" ? ["ok", "✓ Arranged"] : state(r) === "doing" ? ["mid", count(r) ? `${count(r)} of 3 done` : "Arranging"] : r.rank <= n ? ["hot", "Plan now"] : ["ok", "Later"];
const todays = () => S.rows.filter(r => r.rank <= cap());
function progress() {
  const t = todays(), finished = t.filter(r => state(r) === "done").length, going = t.filter(r => state(r) === "doing").length, next = t.find(r => state(r) === "todo");
  const d = 100 * finished / (t.length || 1), p = d + 100 * going / (t.length || 1);
  $("#progress").innerHTML = `<div class="ring" style="--done:${d}%;--part:${p}%"><b>${finished}/${t.length}</b></div>
    <div class="txt"><h3>${finished === t.length && t.length ? "Today's plan is complete" : "Today's discharge plans"}</h3>
    <p>${finished} arranged · ${going} in progress · ${t.length - finished - going} not started</p></div>
    ${next ? `<button class="btn" data-open="${next.row}">Start next patient →</button>` : ""}`;
}
function handover() {
  const open = todays().filter(r => state(r) !== "done");
  $("#sheet").innerHTML = `<h2>Discharge planning handover</h2><p>${new Date().toLocaleDateString()} · ${open.length} of ${todays().length} priority patients still open. Research demonstration, not a clinical record.</p>
    <table><thead><tr><th>Patient</th><th>Chance</th><th>Why</th><th>Still to do</th><th>Note</th></tr></thead><tbody>${open.map(r => `<tr><td>${r.encounter_id}<br>${esc(ageText(r.age))} · ${esc(r.gender)}</td><td>${chance(r.risk)}</td><td>${esc(r.reasons.filter(x => x.effect > 0).slice(0, 2).map(x => x.text).join("; "))}</td>
    <td>${STEPS.map((x, i) => planOf(r).steps[i] ? "" : "☐ " + x + (stepAppt(r, i) ? " (booked, check it)" : "")).filter(Boolean).join("<br>")}</td><td>${esc(planOf(r).note)}</td></tr>`).join("") || '<tr><td colspan="5">Nothing left to hand over.</td></tr>'}</tbody></table>`;
}
const cap = () => Math.min(+$("#cap").value, S.rows.length);
const ageText = a => a.replace(/\[(\d+)-(\d+)\)/, "$1–$2 yrs");
function render() {
  const n = cap(), s = n / S.rows.length, c = S.cmp, m = i100(share(c.model.caught, s)), a = i100(share(c.age.caught, s));
  $("#cap-val").textContent = n;
  $("#cap-note").innerHTML = `Starting the top ${n} reaches about <b>${m} of every 100</b> patients who will need a facility. Choosing by age alone reaches ${a}.`;
  progress();
  const q = S.q.trim(), pool = S.filter === "all" ? S.rows : todays().filter(r => state(r) === S.filter);
  const found = pool.filter(r => !q || String(r.encounter_id).includes(q)), plain = !q && S.filter === "all", shown = found.slice(0, q ? 50 : Math.max(S.limit, n + 5));
  $("#rows").innerHTML = shown.map(r => `<tr tabindex="0" data-open="${r.row}" class="${plain && r.rank === n ? "cut" : ""}"><td>${r.rank}</td><td><b>${r.encounter_id}</b><small>${esc(ageText(r.age))} · ${esc(r.gender)}${r.saved ? " · added by staff" : ""}</small></td>
    <td class="hide-s">${esc((r.reasons.find(x => x.effect > 0) || r.reasons[0]).text)}</td><td><b>${chance(r.risk)}</b></td><td><span class="tag ${badge(r, n)[0]}">${badge(r, n)[1]}</span></td></tr>`).join("") || `<tr><td colspan="5">${q ? "No patient matches that ID." : "No patients here yet."}</td></tr>`;
  $("#more").hidden = shown.length >= found.length;
  if (window.refreshCare) refreshCare();
}
async function score(csv) {
  $("#err").innerHTML = ""; $("#rows").innerHTML = '<tr><td colspan="5">Scoring patients…</td></tr>';
  try {
    const r = await api("/api/board", { csv }); S.saved = (await api("/api/saved")).rows; S.base = r.rows; merge(); S.limit = 25;
    $("#cap").min = Math.min(5, S.rows.length); $("#cap").max = Math.max(1, Math.min(150, Math.ceil(S.rows.length / 2))); render();
    const open = +QS.get("open"); if (open && !S.opened) { S.opened = true; openPatient(S.rows[open - 1].row); }
  } catch (e) { $("#err").innerHTML = `<div class="err">${esc(e.message)}</div>`; if (S.rows.length) render(); else $("#rows").innerHTML = ""; }
}
const save = (name, text) => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type: "text/csv" })); a.download = name; a.click(); };
async function loadList() {
  S.cmp = await get("/api/compare");
  $("#cap").oninput = () => S.rows.length && render();
  $("#q").oninput = e => { S.q = e.target.value; if (S.rows.length) render(); };
  $("#filters").onclick = e => { const b = e.target.closest("[data-f]"); if (!b) return; S.filter = b.dataset.f; $$("#filters .chip").forEach(c => c.classList.toggle("on", c === b)); if (S.rows.length) render(); };
  $("#handover").onclick = () => { if (!S.rows.length) return; handover(); document.body.classList.add("printing"); window.print(); };
  window.onafterprint = () => document.body.classList.remove("printing");
  $("#more").onclick = () => { S.limit = Math.max(S.limit, cap() + 5) + 25; render(); };
  $("#file").onchange = e => { const f = e.target.files[0]; if (f) f.text().then(score); e.target.value = ""; };
  $("#tpl").onclick = async () => save("admissions_template.csv", (await api("/api/sample?n=3")).csv);
  $("#dl").onclick = () => save("planning_list.csv", [["rank", "encounter_id", "chance", "action", "steps_done", "main_reasons"], ...S.rows.map(r => [r.rank, r.encounter_id, r.risk.toFixed(3), r.rank <= cap() ? "plan now" : "later", count(r), '"' + r.reasons.slice(0, 3).map(x => x.text).join("; ") + '"'])].map(r => r.join(",")).join("\n"));
  ensureBoard();
}
let last = null;
let typing = 0;
function openPatient(row) {
  const r = S.rows.find(x => String(x.row) === String(row)); if (!r) return; const now = r.rank <= cap(), plan = planOf(r);
  $("#dr").innerHTML = `<h3>Patient ${r.encounter_id}</h3><p class="cap">${esc(ageText(r.age))} · ${esc(r.gender)} · ${esc(r.admission)} admission · rank ${r.rank} of ${S.rows.length}</p>
    <div class="big">${chance(r.risk)}</div><div>chance of needing a facility (average ${pc(S.cmp.base)})</div><p><span class="tag ${now ? "hot" : "ok"}">${now ? "Plan now" : "Later"}</span></p>
    <h3>Why</h3><ul class="why">${r.reasons.map(x => `<li><span>${esc(x.text)}</span><em class="${x.effect > 0 ? "up" : "dn"}">${x.effect > 0 ? "↑ raises" : "↓ lowers"}</em></li>`).join("")}</ul>
    <h3 style="margin-top:20px">Early steps</h3><p class="cap">1. Arrange &nbsp; 2. Check it happened &nbsp; 3. Done. Practice bookings only: nobody is contacted.</p>
    <div id="flow" aria-live="polite"></div>
    <label for="note"><b>Handover note</b></label><textarea id="note" maxlength="200" placeholder="e.g. daughter visits at 4 pm. No names.">${esc(plan.note)}</textarea>
    <button class="btn" type="button" id="nextp">Save and go to next →</button> <button class="btn ghost" type="button" data-book="${r.encounter_id}">Book appointments</button>
    <p class="cap">The model cannot see home situation or mobility.</p>${r.saved ? '<button class="btn ghost sm" type="button" id="unsave">Remove from worklist</button>' : ""}`;
  if (r.saved) $("#unsave").onclick = async () => {
    try { await send("DELETE", "/api/saved/" + r.encounter_id); closeDrawer(); await loadSaved(); toast("Removed from the worklist"); }
    catch (e) { toast(e.message); }
  };
  renderSteps(r);
  $("#note").oninput = () => { PLAN[r.encounter_id] = Object.assign(planOf(r), { note: $("#note").value.trim() }); if (!typing) busy++; clearTimeout(typing); typing = setTimeout(() => { typing = 0; busy--; keep(r.encounter_id); }, 600); render(); };
  $("#nextp").onclick = () => { const n = todays().find(x => x.rank > r.rank && state(x) === "todo") || todays().find(x => state(x) === "todo" && x !== r); n ? openPatient(n.row) : closeDrawer(); };
  if ($("#drawer").hidden) last = document.activeElement; $("#drawer").hidden = false; $("#drawer .panel").scrollTop = 0; $("#drawer .x").focus();
}
const closeDrawer = () => { $("#drawer").hidden = true; if (last && last.focus) last.focus(); };
document.addEventListener("click", e => { if (e.target.closest("[data-close]")) return closeDrawer(); const o = e.target.closest("[data-open]"); if (o) openPatient(o.dataset.open); });
document.addEventListener("keydown", e => {
  if ($("#drawer").hidden) { if (e.key === "Enter" && e.target.matches("[data-open]")) openPatient(e.target.dataset.open); return; }
  if (e.key === "Escape") closeDrawer(); if (e.key === "Tab") { const f = $$("#drawer .panel button, #drawer .panel input, #drawer .panel textarea"), i = f.indexOf(document.activeElement), n = (i + (e.shiftKey ? -1 : 1) + f.length) % f.length; e.preventDefault(); f[n].focus(); }
});

// ---------- results
const subs = { perf: loadPerf, fair: loadFair, errors: loadErrors, recent: loadRecent, method: loadMethod }, done = {};
function openSub(s) {
  if (!subs[s]) s = "perf";
  $$("#subnav button").forEach(b => { b.classList.toggle("on", b.dataset.sub === s); b.setAttribute("aria-selected", b.dataset.sub === s); });
  $$(".sub").forEach(d => d.classList.toggle("on", d.id === s));
  if (!done[s]) { done[s] = true; subs[s](); }
}
$("#subnav").onclick = e => { const b = e.target.closest("button"); if (b) openSub(b.dataset.sub); };
const valueLabels = suffix => ({ id: "vals", afterDatasetsDraw(ch) { const g = ch.ctx, h = ch.options.indexAxis === "y"; g.save(); g.fillStyle = css("--ink"); g.font = "600 12px Segoe UI"; g.textAlign = h ? "left" : "center"; g.textBaseline = h ? "middle" : "bottom";
  ch.getDatasetMeta(0).data.forEach((b, i) => g.fillText(ch.data.datasets[0].data[i] + suffix, h ? b.x + 6 : b.x, h ? b.y : b.y - 3)); g.restore(); } });
const bars = (id, labels, data, colours, max, suffix, horizontal, min = 0) => chart(id, { type: "bar", data: { labels, datasets: [{ data, backgroundColor: colours, borderRadius: 5, maxBarThickness: 34 }] },
  options: { indexAxis: horizontal ? "y" : "x", plugins: { legend: { display: false }, tooltip: { callbacks: { label: i => i.raw + suffix } } }, scales: horizontal ? { x: { min, max, display: false }, y: { grid: { display: false } } } : { y: { min, max, display: false }, x: { grid: { display: false } } } }, plugins: [valueLabels(suffix)] });

async function loadPerf() {
  const [c, r, rep] = await Promise.all([get("/api/compare"), get("/api/results"), get("/api/repro")]);
  $("#perf-stats").innerHTML = stat(f3(r.final.calibrated.roc_auc), "ROC-AUC of the final model") + stat(f3(c.age_auc), "ROC-AUC using age alone") +
    stat(`+${i100(share(c.model.caught, .1)) - i100(share(c.age.caught, .1))}`, "more patients found per 100, planning for 10%");
  bars("c-models", ["Age alone", "Logistic reg.", "Random forest", "XGBoost"], [c.age_auc, r.models.LR.tuned.roc_auc, r.models.RF.tuned.roc_auc, r.models.XGB.tuned.roc_auc].map(x => +x.toFixed(3)), ["#d99a14", "#7aa9c9", "#7aa9c9", "#0f6b7a"], 0.84, "", true, 0.5);
  const line = (label, data, colour, dash) => ({ label, data, borderColor: colour, backgroundColor: colour, borderDash: dash, pointRadius: 0, borderWidth: 2.5 });
  chart("c-gain", { type: "line", data: { labels: c.shares, datasets: [line("Model", c.model.caught.map(i100), "#0f6b7a"), line("Age alone", c.age.caught.map(i100), "#d99a14"), line("Random", c.shares, "#9aa5b1", [5, 4])] },
    options: { interaction: { mode: "index", intersect: false }, plugins: { legend: { position: "bottom", labels: { usePointStyle: true, pointStyle: "line" } }, tooltip: { callbacks: { title: i => `Planning for ${i[0].label}% of patients`, label: i => `${i.dataset.label}: ${i.raw} of 100 found` } } },
      scales: { x: { title: { display: true, text: "Patients planned for (%)" }, ticks: { maxTicksLimit: 7 }, grid: { display: false } }, y: { min: 0, max: 100, title: { display: true, text: "Found (%)" } } } } });
  table($("#t-repro"), ["Model", "Paper ROC-AUC", "Our rebuild"], [["Logistic regression", "0.642", "LR"], ["Random forest", "0.630", "RF"], ["XGBoost", "0.667", "XGB"], ["Neural network", "0.579", "MLP"]].map(([n, p, k]) => [n, p, f3(rep[k].encounter_split.roc_auc)]));
}
const recallChart = (id, subgroups, list, horizontal) => {
  const rows = list.map(([k, label]) => [label, subgroups.find(s => s.group === k)]).filter(x => x[1]);
  bars(id, rows.map(x => x[0]), rows.map(x => i100(x[1].recall)), rows.map(x => x[1].recall < 0.6 ? "#c4502f" : "#0f6b7a"), horizontal ? 100 : 105, "%", horizontal);
};
async function loadFair() {
  const r = await get("/api/results"), g = k => r.subgroups.find(s => s.group === k);
  recallChart("c-fair", r.subgroups, [["<50", "Under 50"], ["50-69", "50 to 69"], ["70+", "70 and over"], ["Female", "Women"], ["Male", "Men"], ["Caucasian", "Caucasian"], ["AfricanAmerican", "African American"], ["Other/Unknown", "Other race"]], true);
  $("#fair-note").innerHTML = `<b>Main gap:</b> ${pc(g("Caucasian").recall)} of needs found for Caucasian patients, ${pc(g("AfricanAmerican").recall)} for African American patients; ${pc(g("Female").recall)} for women against ${pc(g("Male").recall)} for men. Red bars are below 60%; low values for younger groups partly reflect how few of them need a facility. Reported, not yet fixed.`;
}
async function loadErrors() {
  const r = await get("/api/system-eval"), e = r.errors;
  const KIND = { "found (true positive)": "Correctly flagged", "missed (false negative)": "Missed", "false alarm (false positive)": "False alarm", "correctly left (true negative)": "Correctly not flagged" };
  table($("#t-cases"), ["Result", "Age", "Chance", "Main reasons"], r.cases.map(c => [KIND[c.kind], c.age.replace("-", "–"), pc(c.risk), esc(c.reasons.slice(0, 2).map(x => x.text).join("; "))]));
  const m = e["missed (false negative)"], f = e["found (true positive)"];
  $("#err-note").innerHTML = `<b>Why patients are missed:</b> ${pc(m.share_under_70)} of missed patients are under 70, against ${pc(f.share_under_70)} of those found. The model leans heavily on age.`;
  table($("#t-robust"), ["Situation", "ROC-AUC"], r.robustness.map(x => [x.condition, f3(x.roc_auc)]));
  table($("#t-parts"), ["Version", "ROC-AUC", "Brier"], r.ablation.map(x => [x.component, f3(x.roc_auc), x.brier === null ? "–" : f3(x.brier)]));
  table($("#t-cost"), ["Model", "Training", "ROC-AUC"], Object.entries(r.cost).map(([n, c]) => [n, c.train_seconds.toFixed(1) + " s", f3(c.roc_auc)]));
  const s = r.resources;
  $("#cost-note").textContent = `One patient with reasons: ${s.one_patient_ms_median} ms. 300 patients: ${s.batch_300_seconds} s. Model file ${s.model_file_mb} MB. Ordinary laptop, no GPU, no paid services.`;
}
async function loadRecent() {
  const r = await get("/api/ny"), t = r.transfer, w = r.workload[0], g = k => r.subgroups.find(s => s.group === k);
  $("#ny-stats").innerHTML = stat(f3(r.final.roc_auc), `ROC-AUC on 2023 patients (age alone ${f3(r.age_auc)})`) + stat(`${i100(w.model)} vs ${i100(w.age)}`, "found per 100, planning for 10%: model vs age") + stat(r.n.test_2023.toLocaleString(), "admissions tested from 2023");
  table($("#t-transfer"), ["Trained on", "ROC-AUC", "Predicts", "Actual"], [["1999–2008", f3(t.old_1999_2008.roc_auc), pc(t.old_mean_predicted), pc(t.actual_rate)], ["2021", f3(t.new_2021.roc_auc), pc(t.new_mean_predicted), pc(t.actual_rate)]]);
  recallChart("c-ny", r.subgroups, [["Not Span/Hispanic", "Not Hispanic"], ["Spanish/Hispanic", "Hispanic"], ["White", "White"], ["Black/African American", "Black"], ["Other Race", "Other race"]], false);
  $("#ny-note").innerHTML = `<b>Main gap:</b> ${pc(g("Not Span/Hispanic").recall)} of needs found for non-Hispanic patients, only ${pc(g("Spanish/Hispanic").recall)} for Hispanic patients.`;
}
async function loadMethod() {
  const r = await get("/api/results");
  table($("#t-imb"), ["Method", "ROC-AUC", "Brier"], [["none", "Nothing (chosen)"], ["class_weight", "Class weights"], ["SMOTE", "SMOTE"]].map(([k, n]) => [n, f3(r.imbalance[k].at_0_5.roc_auc), f3(r.imbalance[k].at_0_5.brier)]));
  table($("#t-abl"), ["Information", "ROC-AUC"], [["Demographics + admission details", "Admission details"], ["+ prior visits and earlier stays", "+ history"], ["+ working diagnosis and admitting specialty", "+ diagnosis, specialty"]].map(([k, n]) => [n, f3(r.ablation[k].roc_auc)]));
}

$("#theme").onclick = () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next; try { localStorage.setItem("dpd-theme", next); } catch (e) { } paint();
  Object.keys(charts).forEach(k => { charts[k].destroy(); delete charts[k]; }); Object.keys(done).forEach(k => delete done[k]);   // redraw charts in the new colours
  const on = $("#subnav button.on"); if (on) openSub(on.dataset.sub);
};


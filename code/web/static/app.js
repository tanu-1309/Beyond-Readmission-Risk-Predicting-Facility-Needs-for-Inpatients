"use strict";
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const f3 = x => (+x).toFixed(3), f2 = x => (+x).toFixed(2), pc = x => (100 * x).toFixed(1) + "%";
const NAMES = { LR: "Logistic regression", RF: "Random forest", XGB: "XGBoost", MLP: "MLP / DNN" };
const STRATS = ["none", "class_weight", "SMOTE", "threshold"];
const SCOL = { none: "#9aa5b1", class_weight: "#1f7a8c", SMOTE: "#e07a5f", threshold: "#3d405b" };
const isDark = () => { const t = document.documentElement.dataset.theme; return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches; };
function setChartTheme() {
  const d = isDark();
  Chart.defaults.font.family = '"Segoe UI",system-ui,sans-serif';
  Chart.defaults.font.size = 12;
  Chart.defaults.color = d ? "#92a3b5" : "#5b6b7d";
  Chart.defaults.borderColor = d ? "#233244" : "#e6ebf0";
  Chart.defaults.maintainAspectRatio = false;
  Chart.defaults.elements.bar.borderRadius = 6;
  Chart.defaults.elements.bar.borderSkipped = false;
  Chart.defaults.plugins.legend.labels.usePointStyle = true;
  Chart.defaults.plugins.legend.labels.boxWidth = 8;
  Chart.defaults.plugins.tooltip.backgroundColor = d ? "#e7eef5" : "#13233a";
  Chart.defaults.plugins.tooltip.titleColor = d ? "#0a121b" : "#fff";
  Chart.defaults.plugins.tooltip.bodyColor = d ? "#0a121b" : "#fff";
  Chart.defaults.plugins.tooltip.padding = 10;
  Chart.defaults.plugins.tooltip.cornerRadius = 8;
  Chart.defaults.animation.duration = 500;
}
setChartTheme();

async function api(path, body) {
  const r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : undefined);
  if (!r.ok) throw new Error((await r.text()) || r.status);
  return r.json();
}
const charts = {};
function chart(id, cfg) { if (charts[id]) charts[id].destroy(); charts[id] = new Chart($("#" + id), cfg); return charts[id]; }
function table(el, head, rows, numFrom = 1) {
  const isNum = i => Array.isArray(numFrom) ? numFrom.includes(i) : i >= numFrom;
  el.innerHTML = "<thead><tr>" + head.map((h, i) => `<th class="${isNum(i) ? "num" : ""}">${h}</th>`).join("") + "</tr></thead><tbody>" +
    rows.map(r => "<tr>" + r.map((c, i) => `<td class="${isNum(i) ? "num" : ""}">${c}</td>`).join("") + "</tr>").join("") + "</tbody>";
}
const skeleton = () => '<div class="skeleton"></div>';

// ---------- tabs
const loaded = {};
const TITLES = { clinic: "Today's discharge worklist", overview: "Project overview", repro: "Reproduction of the published baseline", compare: "Model comparison", extension: "Imbalance strategies",
  fairness: "Is it fair?", live: "Live evaluator", risk: "Check one patient", local: "Check on your data", v2: "How accurate is it?", worklist: "Discharge worklist" };
let currentTab = "clinic";
function openTab(t) {
  currentTab = t;
  { const b = $(`#nav button[data-tab="${t}"]`), m = $("#more"); if (b && m && m.contains(b)) m.open = true; }
  $$("#nav button").forEach(x => x.classList.toggle("active", x.dataset.tab === t));
  $$(".tab").forEach(x => x.classList.toggle("active", x.id === t));
  $("#page-title").textContent = TITLES[t] || t;
  document.title = (TITLES[t] || t) + " · Readmission Evaluator";
  window.scrollTo({ top: 0 });
  if (!loaded[t] && loaders[t]) { loaded[t] = true; loaders[t](); }
}
$("#nav").addEventListener("click", e => { const b = e.target.closest("button"); if (b) openTab(b.dataset.tab); });
document.addEventListener("click", e => { const g = e.target.closest("[data-go]"); if (g) openTab(g.dataset.go); });
$("#theme").addEventListener("click", () => {
  const next = isDark() ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem("theme", next); } catch (e) { }
  setChartTheme();
  Object.keys(charts).forEach(k => { charts[k].destroy(); delete charts[k]; });
  Object.keys(loaded).forEach(k => delete loaded[k]);
  openTab(currentTab);
});

// ---------- overview
async function loadOverview() {
  const { cohort: c, split: s } = await api("/api/overview");
  $("#ov-stats").innerHTML = [
    [c.after_exclusions.toLocaleString(), "encounters (after exclusions)"], [c.patients.toLocaleString(), "unique patients"],
    [c.n_features, "features per encounter"], [pc(c.prevalence), "readmitted in under 30 days"],
    [s.test.toLocaleString(), `test encounters (${s.test_pos.toLocaleString()} readmitted)`]
  ].map(([v, l]) => `<div class="stat"><b>${v}</b><span>${l}</span></div>`).join("");
}

// ---------- reproduction
async function loadRepro() {
  const { repro, meta } = await api("/api/reproduction");
  const pub = { LR: null, RF: null, XGB: 0.667, MLP: 0.579 };
  table($("#repro-table"), ["Model", "Published AUC", "Ours: P1 protocol", "Ours: patient split", "95% CI (patient split)"],
    Object.keys(NAMES).map(m => [NAMES[m], pub[m] ? f3(pub[m]) : "not retained", f3(repro[m].encounter_split.roc_auc), f3(repro[m].patient_split.roc_auc),
      `${f3(repro[m].patient_split.auc_ci[0])} to ${f3(repro[m].patient_split.auc_ci[1])}`]));
  chart("repro-chart", {
    type: "bar",
    data: {
      labels: Object.values(NAMES), datasets: [
        { label: "Published (P1)", data: Object.keys(NAMES).map(m => pub[m]), backgroundColor: "#1b2a41" },
        { label: "Ours: P1 protocol (random encounter split)", data: Object.keys(NAMES).map(m => repro[m].encounter_split.roc_auc), backgroundColor: "#e07a5f" },
        { label: "Ours: patient-level split", data: Object.keys(NAMES).map(m => repro[m].patient_split.roc_auc), backgroundColor: "#1f7a8c" }]
    },
    options: { scales: { y: { min: 0.55, max: 0.7, title: { display: true, text: "ROC-AUC" } } }, plugins: { legend: { position: "bottom" } } }
  });
  const x = repro.XGB;
  $("#repro-note").innerHTML = `XGBoost positive-class F1 at threshold 0.5 under P1's protocol is <b>${f3(x.encounter_split.f1)}</b> (P1 reports 0.032), so the same recall collapse reproduces. ` +
    `<b>${meta.patients_in_both_encounter_split.toLocaleString()}</b> patients appear on both sides of an encounter-level split; moving to a patient-level split lowers XGBoost AUC by ` +
    `<b>${f3(x.encounter_split.roc_auc - x.patient_split.roc_auc)}</b>, inside the CI width. The MLP gap versus P1 is not like-for-like because P1 reports no architecture.`;
}

// ---------- comparison
async function loadCompare() {
  const { models, shap } = await api("/api/comparison");
  const ms = Object.keys(NAMES);
  table($("#cmp-table"), ["Model", "ROC-AUC", "PR-AUC", "Recall", "Precision", "F1", "Brier", "Accuracy"],
    ms.map(m => { const p = models[m]; return [NAMES[m], f3(p.roc_auc), f3(p.pr_auc), f3(p.recall), f3(p.precision), f3(p.f1), f3(p.brier), f3(p.acc)]; }));
  const lo = 0.64, hi = 0.70, pos = v => ((v - lo) / (hi - lo) * 100).toFixed(1) + "%";
  $("#ci-bars").innerHTML = ms.map(m => { const p = models[m];
    return `<div class="ci"><span>${NAMES[m]}</span><div class="track"><div class="range" style="left:${pos(p.auc_ci[0])};width:calc(${pos(p.auc_ci[1])} - ${pos(p.auc_ci[0])})"></div><div class="dot" style="left:${pos(p.roc_auc)}"></div></div><span class="muted">${f3(p.roc_auc)} (${f3(p.auc_ci[0])}–${f3(p.auc_ci[1])})</span></div>`; }).join("");
  const top = shap.slice(0, 12);
  chart("shap-chart", { type: "bar", data: { labels: top.map(t => t.feature), datasets: [{ data: top.map(t => t.value), backgroundColor: "#1f7a8c" }] },
    options: { indexAxis: "y", plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: "mean |SHAP|" } } } } });
}

// ---------- extension
let EXT = null;
async function loadExt() {
  EXT = await api("/api/extension");
  drawExt();
  $("#ext-metric").onchange = drawExt;
  table($("#ext-table"), ["Model", "Strategy", "ROC-AUC", "95% CI", "PR-AUC", "Recall", "Precision", "F1", "Flagged", "Threshold"],
    EXT.map(r => [NAMES[r.model], r.strategy, f3(r.roc_auc), `${f3(r.auc_lo)}–${f3(r.auc_hi)}`, f3(r.pr_auc), f3(r.recall), f3(r.precision), f3(r.f1), pc(r.flagged), f2(r.thr)]), 2);
}
function drawExt() {
  const m = $("#ext-metric").value, ms = ["LR", "RF", "XGB"];
  chart("ext-chart", { type: "bar",
    data: { labels: ms.map(x => NAMES[x]), datasets: STRATS.map(s => ({ label: s.replace("_", " "), backgroundColor: SCOL[s],
      data: ms.map(x => EXT.find(r => r.model === x && r.strategy === s)[m]) })) },
    options: { plugins: { legend: { position: "bottom" }, tooltip: { callbacks: { label: c => `${c.dataset.label}: ${f3(c.parsed.y)}` } } }, scales: { y: { beginAtZero: true } } } });
}

// ---------- fairness
let FAIR = null;
async function loadFair() {
  FAIR = await api("/api/fairness");
  $("#fa-model").onchange = $("#fa-attr").onchange = drawFair;
  drawFair();
}
function drawFair() {
  const m = $("#fa-model").value, a = $("#fa-attr").value;
  const rows = FAIR.filter(r => r.model === m && r.group === a);
  const levels = [...new Set(rows.map(r => r.level))];
  const mk = (id, key) => chart(id, { type: "bar", data: { labels: levels, datasets: STRATS.filter(s => rows.some(r => r.strategy === s)).map(s => ({ label: s.replace("_", " "),
    backgroundColor: SCOL[s], data: levels.map(l => (rows.find(r => r.strategy === s && r.level === l) || {})[key]) })) },
    options: { plugins: { legend: { display: id === "fa-flag", position: "bottom" } }, scales: { y: { beginAtZero: true, max: 1 } } } });
  mk("fa-fnr", "FNR"); mk("fa-fpr", "FPR"); mk("fa-flag", "flag_rate");
  const strats = [...new Set(rows.map(r => r.strategy))];
  table($("#fa-gap"), ["Strategy", "FNR gap (max − min)", "FPR gap (max − min)"], strats.map(s => {
    const r = rows.filter(x => x.strategy === s), g = k => Math.max(...r.map(x => x[k])) - Math.min(...r.map(x => x[k]));
    return [s.replace("_", " "), f3(g("FNR")), f3(g("FPR"))]; }));
}

// ---------- live evaluator
let bestThr = 0.5;
async function runLive() {
  const btn = $("#lv-run"), st = $("#lv-status");
  btn.disabled = true; st.className = "status"; st.textContent = "Training / evaluating… (first run of a model can take up to a minute)";
  try {
    const r = await api("/api/evaluate", { model: $("#lv-model").value, strategy: $("#lv-strat").value, threshold: +$("#lv-thr").value });
    bestThr = r.best_threshold; st.textContent = `Validation-tuned threshold: ${f2(bestThr)} · test set n=${r.n_test.toLocaleString()}`;
    const m = r.metrics;
    $("#lv-kpis").innerHTML = [["ROC-AUC", f3(m.roc_auc)], ["PR-AUC", f3(m.pr_auc)], ["Recall", f3(m.recall)], ["Precision", f3(m.precision)], ["F1", f3(m.f1)], ["Brier", f3(m.brier)], ["Flagged", pc(m.flagged)], ["Accuracy", pc(m.accuracy)]]
      .map(([l, v]) => `<div class="kpi"><span>${l}</span><b>${v}</b></div>`).join("");
    const line = (id, x, y, color, xl, yl, diag, hline) => chart(id, { type: "line", data: { datasets: [{ data: x.map((v, i) => ({ x: v, y: y[i] })), borderColor: color, pointRadius: 0, borderWidth: 2 },
      ...(diag ? [{ data: [{ x: 0, y: 0 }, { x: diag, y: diag }], borderColor: "#9aa5b1", borderDash: [5, 4], pointRadius: 0, borderWidth: 1 }] : []),
      ...(hline != null ? [{ data: [{ x: 0, y: hline }, { x: 1, y: hline }], borderColor: "#9aa5b1", borderDash: [5, 4], pointRadius: 0, borderWidth: 1 }] : [])] },
      options: { parsing: false, plugins: { legend: { display: false } }, scales: { x: { type: "linear", title: { display: true, text: xl }, min: 0 }, y: { title: { display: true, text: yl }, min: 0 } } } });
    line("lv-roc", r.roc.x, r.roc.y, "#1f7a8c", "False-positive rate", "True-positive rate", 1);
    line("lv-pr", r.pr.x, r.pr.y, "#e07a5f", "Recall", "Precision", null, r.pr.base);
    line("lv-cal", r.calibration.x, r.calibration.y, "#3d405b", "Mean predicted", "Observed rate", Math.max(...r.calibration.x));
    const c = r.confusion, tot = c.tn + c.fp + c.fn + c.tp;
    const cell = (v, lab, col) => `<div class="c" style="background:${col}">${v.toLocaleString()}<small>${lab} · ${(100 * v / tot).toFixed(1)}%</small></div>`;
    $("#lv-cm").innerHTML = `<div></div><div class="h">Predicted no</div><div class="h">Predicted yes</div>
      <div class="h">Actual no</div>${cell(c.tn, "true negative", "#d6ecdf")}${cell(c.fp, "false positive", "#f8e8bd")}
      <div class="h">Actual yes</div>${cell(c.fn, "false negative", "#fbd9cf")}${cell(c.tp, "true positive", "#bfe3ea")}`;
    table($("#lv-sub"), ["Attribute", "Group", "n", "Readmitted", "FNR", "FPR", "Flag rate"], r.subgroups.map(s => [s.attribute, s.group, s.n.toLocaleString(), s.readmitted, f3(s.FNR), f3(s.FPR), f3(s.flag_rate)]), 2);
  } catch (e) { st.className = "status error"; st.textContent = "Error: " + e.message; }
  btn.disabled = false;
}
function loadLive() {
  $("#lv-thr").oninput = e => { $("#lv-thr-val").textContent = f2(e.target.value); };
  $("#lv-thr").onchange = runLive;
  $("#lv-run").onclick = runLive;
  $("#lv-best").onclick = () => { $("#lv-thr").value = bestThr; $("#lv-thr-val").textContent = f2(bestThr); runLive(); };
  $("#lv-model").onchange = $("#lv-strat").onchange = runLive;
  runLive();
}

// ---------- risk calculator
let SCHEMA = null, riskMode = "custom";
async function loadRisk() {
  SCHEMA = await api("/api/schema");
  $("#rk-idx").max = SCHEMA.n_test - 1;
  buildForm();
  $("#rk-mode").onclick = e => { const b = e.target.closest("button"); if (!b) return; riskMode = b.dataset.mode;
    $$("#rk-mode button").forEach(x => x.classList.toggle("active", x === b)); $("#rk-custom").hidden = riskMode !== "custom"; $("#rk-test").hidden = riskMode !== "test"; };
  $("#rk-go").onclick = estimate; $("#rk-reset").onclick = buildForm;
  $("#rk-load").onclick = () => loadTest($("#rk-idx").value); $("#rk-rand").onclick = () => loadTest("random");
  estimate();
}
const shownNum = (k, v) => k === "age_num" ? `${+v - 5}–${+v + 5}` : v;
function buildForm() {
  $("#rk-form").innerHTML = SCHEMA.numeric.map(n => `<label>${n.label}<div class="rng"><input type="range" data-k="${n.key}" min="${n.min}" max="${n.max}" step="${n.key === "age_num" ? 10 : 1}" value="${n.default}"><output>${shownNum(n.key, n.default)}</output></div></label>`).join("") +
    SCHEMA.categorical.map(c => `<label>${c.label}<select data-k="${c.key}">${c.options.map(o => `<option value="${o.value}" ${o.value === c.default ? "selected" : ""}>${o.label}</option>`).join("")}</select></label>`).join("");
  $$("#rk-form input[type=range]").forEach(i => i.oninput = () => { i.nextElementSibling.textContent = shownNum(i.dataset.k, i.value); });
}
function formValues() { const v = {}; $$("#rk-form [data-k]").forEach(e => v[e.dataset.k] = e.value); return v; }
function showRisk(r, extra = "") {
  const col = { High: "#e07a5f", Medium: "#e3b341", Low: "#3aa987" }[r.level];
  const p = Math.min(100, r.risk * 100 * 2.5);
  const mx = Math.max(...r.factors.map(f => Math.abs(f.shap)));
  $("#rk-out").className = "";
  $("#rk-out").innerHTML = `<div class="riskhead"><div class="ring" style="--p:${p.toFixed(1)};--c:${col}"><div><span><b>${mult(r.risk, r.base_rate || 0.111)}</b><small>average</small></span></div></div>
    <div><span class="pill ${r.level}">${LVL_TXT[r.level]}</span>
    <p class="muted" style="margin-top:8px">Model score ${(r.risk * 100).toFixed(1)}%, about ${mult(r.risk, r.base_rate || 0.111)} the average (${pc(r.base_rate || 0.111)}). ${r.level === "High" ? "Follow-up is recommended." : r.level === "Medium" ? "Worth keeping an eye on." : "Below the follow-up cut-off."}</p>${extra}</div></div>
    <h3>Why this score</h3>` + r.factors.map(f => `<div class="fac"><span title="${f.feature}">${f.feature.replace(/_/g, " ")} = ${+f.value.toFixed(2)}</span><div class="bar"><i class="${f.shap > 0 ? "up" : "dn"}" style="width:${(Math.abs(f.shap) / mx * 50).toFixed(1)}%"></i></div><span class="v">${f.shap > 0 ? "+" : ""}${f2(f.shap)}</span></div>`).join("") +
    `<p class="muted small">Orange raises risk, teal lowers it (SHAP, log-odds). The ring shows how many times the average risk this is.</p>`;
}
async function estimate() {
  if (riskMode === "test") return loadTest($("#rk-idx").value);
  $("#rk-out").innerHTML = skeleton();
  try { showRisk(await api("/api/predict", { values: formValues() })); }
  catch (e) { $("#rk-out").innerHTML = `<span class="error">Error: ${e.message}</span>`; }
}
async function loadTest(idx) {
  $("#rk-out").innerHTML = skeleton();
  try {
    const r = await api(`/api/patient?idx=${idx}`);
    $("#rk-idx").value = r.idx;
    $("#rk-tinfo").textContent = `Test patient #${r.idx}: ${r.gender}, age ${r.age_group}, race group ${r.race}`;
    showRisk(r, `<p><b>Actual outcome:</b> ${r.actual ? "readmitted within 30 days" : "not readmitted within 30 days"}</p>`);
  } catch (e) { $("#rk-out").innerHTML = `<span class="error">Error: ${e.message}</span>`; }
}


// ---------- model v3 (tab id "v2" kept)
let IMP = null;
async function loadV2() {
  IMP = await api("/api/v1/improvement");
  { const n = IMP.n_test, pos = IMP.n_pos, row = m => { const tp = m.recall * pos, fl = m.flagged * n; return { catches: m.recall, flagged: m.flagged, acc: 1 - (fl - tp + pos - tp) / n, auc: m.roc_auc }; };
    const a = row(IMP.phase1), b = row(IMP.v3), o = x => Math.round(x * 100);
    const col = (t, r, hl) => `<div class="lc ${hl ? "Low" : "flag"}"><b>${o(r.acc)}%</b><span>${t}</span><small>accuracy · flags ${pc(r.flagged)} · catches ${o(r.catches)} of 100 returns · ranking score ${f3(r.auc)}</small></div>`;
    $("#v2-honest").innerHTML = `<h2>Why our accuracy looks lower than the paper's</h2><div class="lvl-cards" style="grid-template-columns:repeat(2,1fr)">${col("Paper-style model (0.5 cut-off)", a, false)}${col("Our model v3 (follow-up cut-off)", b, true)}</div>
      <p>About ${o(1 - pos / n)} in 100 patients are <b>not</b> readmitted, so a model that says "no" for almost everyone already scores about ${o(1 - pos / n)}% accuracy. The paper-style models do nearly that: they flag very few patients and catch only ${o(a.catches)} in 100 returns. Ours is set to find returning patients, so it flags more people, catches ${o(b.catches)} in 100, and its plain accuracy is lower. On ranking quality (ROC-AUC), ours is higher.</p>`; }
  $("#v2-w").textContent = "equal weights"; $("#v2-cal").textContent = IMP.calibrator;
  const p1 = IMP.phase1, p1c = IMP.phase1_cost, v2 = IMP.v2, v3 = IMP.v3, sg = x => (x >= 0 ? "+" : "") + f3(x);
  table($("#v2-table"), ["Held-out test set", "Phase I model", "Model v2", "Model v3", "v3 vs Phase I"], [
    ["ROC-AUC", f3(p1.roc_auc), f3(v2.roc_auc), `<b>${f3(v3.roc_auc)}</b>`, sg(v3.roc_auc - p1.roc_auc)],
    ["PR-AUC", f3(p1.pr_auc), f3(v2.pr_auc), `<b>${f3(v3.pr_auc)}</b>`, sg(v3.pr_auc - p1.pr_auc)],
    ["Brier score (lower is better)", f3(p1.brier), f3(v2.brier), f3(v3.brier), sg(v3.brier - p1.brier)],
    ["Calibration error (ECE)", f3(p1.ece), f3(v2.ece), f3(v3.ece), sg(v3.ece - p1.ece)],
    [`Expected cost per patient at ${IMP.cost_ratio_assumed}:1 (best threshold)`, f3(p1c.cost_per_patient), f3(v2.cost_per_patient), f3(v3.cost_per_patient), sg(v3.cost_per_patient - p1c.cost_per_patient)]], 1);
  const d1 = IMP.delta_vs_phase1, d2 = IMP.delta_vs_v2;
  $("#v2-note").innerHTML = `ROC-AUC rose <b>${sg(d1.auc)}</b> over the Phase I model (95% patient-bootstrap CI ${f3(d1.auc_ci[0])} to ${f3(d1.auc_ci[1])}) and <b>${sg(d2.auc)}</b> over v2 (CI ${f3(d2.auc_ci[0])} to ${f3(d2.auc_ci[1])}): real, but small. ` +
    `PR-AUC change vs Phase I is ${sg(d1.pr)} (CI ${f3(d1.pr_ci[0])} to ${f3(d1.pr_ci[1])}), ${d1.pr_ci[0] <= 0 && d1.pr_ci[1] >= 0 ? "not distinguishable from zero" : "significant"}, and the cost per patient did not improve. Better ranking did not turn into a better follow-up policy.`;
  const diag = [{ x: 0, y: 0 }, { x: 0.4, y: 0.4 }];
  chart("v2-cal-chart", { type: "line", data: { datasets: [
    { label: "Phase I model", data: IMP.calibration.phase1.pred.map((p, i) => ({ x: p, y: IMP.calibration.phase1.obs[i] })), borderColor: "#e07a5f", pointRadius: 3 },
    { label: "Model v3", data: IMP.calibration.v3.pred.map((p, i) => ({ x: p, y: IMP.calibration.v3.obs[i] })), borderColor: "#1f7a8c", pointRadius: 3 },
    { label: "Perfect", data: diag, borderColor: "#9aa5b1", borderDash: [5, 4], pointRadius: 0 }] },
    options: { parsing: false, plugins: { legend: { position: "bottom" } }, scales: { x: { type: "linear", min: 0, title: { display: true, text: "Mean predicted risk" } }, y: { min: 0, title: { display: true, text: "Observed rate" } } } } });
  $("#v2-ratio").value = IMP.cost_ratio_assumed; $("#v2-ratio-val").textContent = IMP.cost_ratio_assumed;
  $("#v2-ratio").oninput = e => { $("#v2-ratio-val").textContent = e.target.value; drawCost(); };
  drawCost();
}
function drawCost() {
  const r = +$("#v2-ratio").value, c = IMP.curve, n = IMP.n_test, pos = IMP.n_pos;
  const cost = k => (k[2] * r + k[1]) / n;      // k = [tp, fp, fn, tn]
  const v3 = c.v3.map(cost), v2 = c.v2.map(cost), base = c.phase1.map(cost), nothing = pos * r / n, all = (n - pos) / n;
  const best = v3.indexOf(Math.min(...v3)), k = c.v3[best], tp = k[0], fp = k[1];
  chart("v2-cost-chart", { type: "line", data: { labels: c.t, datasets: [
    { label: "Model v3", data: v3, borderColor: "#1f7a8c", pointRadius: 0, borderWidth: 2 },
    { label: "Model v2", data: v2, borderColor: "#3d405b", pointRadius: 0, borderWidth: 1.5 },
    { label: "Phase I model", data: base, borderColor: "#e07a5f", pointRadius: 0, borderWidth: 1.5 },
    { label: "Flag nobody", data: c.t.map(() => nothing), borderColor: "#9aa5b1", borderDash: [5, 4], pointRadius: 0, borderWidth: 1 },
    { label: "Flag everybody", data: c.t.map(() => all), borderColor: "#c9d1d9", borderDash: [2, 3], pointRadius: 0, borderWidth: 1 }] },
    options: { plugins: { legend: { position: "bottom" } }, scales: { x: { title: { display: true, text: "Threshold" }, ticks: { maxTicksLimit: 10 } }, y: { beginAtZero: true, title: { display: true, text: "Expected cost per patient (follow-up units)" } } } } });
  const saved = (nothing - v3[best]) / nothing;
  $("#v2-opt").innerHTML = `Best threshold at ${r}:1 is <b>${f2(c.t[best])}</b>: flags ${pc((tp + fp) / n)} of discharges, catches ${pc(tp / pos)} of readmissions, ${pc(tp / Math.max(tp + fp, 1))} of flags are correct. ` +
    `Expected cost is <b>${Math.abs(saved * 100).toFixed(0)}%</b> ${saved >= 0 ? "lower" : "higher"} than flagging nobody.`;
}

// ---------- clinical worklist
const DISPO = { 1: "home", 2: "a short-term hospital", 3: "a skilled nursing facility", 4: "intermediate care", 5: "another inpatient facility", 6: "home with health service", 7: "left against advice", 8: "home IV provider", 22: "a rehab facility", 23: "long-term care", 28: "a psychiatric hospital" };
const PREFIX = { diag_1: "Primary diagnosis", diag_2: "Second diagnosis", diag_3: "Third diagnosis", medical_specialty: "Specialty", payer_code: "Payer", race: "Race", gender: "Gender",
  A1Cresult: "HbA1c", max_glu_serum: "Glucose test", change: "Medication change", diabetesMed: "On diabetes medication", admission_type_id: "Admission type", admission_source_id: "Admission source" };
const plural = (n, w) => `${n} ${w}${+n === 1 ? "" : "s"}`;
function plainFactor(key, value) {
  const v = Math.round(value * 10) / 10, n = Math.round(value);
  const num = { number_inpatient: () => plural(n, "inpatient stay") + " in the past year", number_emergency: () => plural(n, "emergency visit") + " in the past year",
    number_outpatient: () => plural(n, "outpatient visit") + " in the past year", time_in_hospital: () => `${n}-day stay`, num_medications: () => plural(n, "medication"),
    number_diagnoses: () => plural(n, "diagnosis").replace("diagnosiss", "diagnoses"), num_lab_procedures: () => plural(n, "lab test"), num_procedures: () => plural(n, "procedure"),
    age_num: () => `Age ${n}`, prior_enc: () => plural(n, "earlier admission") + " on record", prior_bounce: () => plural(n, "earlier 30-day return"),
    prior_los_sum: () => `${n} days in hospital on earlier stays` };
  if (key === "prev_was_bounce") return value >= 1 ? "Last stay was a bounce-back" : "Last stay was not a bounce-back";
  if (num[key]) return num[key]();
  const m = key.match(/^(.*?)_([^_].*)$/);
  let pre = null, val = null;
  for (const p of [...Object.keys(PREFIX), "discharge_disposition_id"]) if (key.startsWith(p + "_")) { pre = p; val = key.slice(p.length + 1); break; }
  if (!pre) { const med = key.match(/^(.*)_(No|Steady|Up|Down)$/); if (med) { pre = med[1]; val = med[2]; } }
  if (!pre) return key.replace(/_/g, " ");
  const on = value >= 0.5, drug = pre.replace(/-/g, "/");
  if (pre === "discharge_disposition_id") { const d = DISPO[val] || "facility " + val; return on ? `Discharged to ${d}` : `Not discharged to ${d}`; }
  if (PREFIX[pre]) return on ? `${PREFIX[pre]}: ${val}` : `${PREFIX[pre]} is not ${val}`;
  const cap = drug.charAt(0).toUpperCase() + drug.slice(1);
  if (val === "No") return on ? `Not on ${drug}` : `On ${drug}`;
  const verb = { Steady: "dose unchanged", Up: "dose increased", Down: "dose decreased" }[val] || val;
  return on ? `${cap} ${verb}` : `${cap}: not "${verb}"`;
}
const ACTIONS = {
  High: ["Phone call within 48 hours of discharge", "Medication review before the patient leaves", "Book a clinic visit within 7 days", "Check the patient can get medicines and transport"],
  Medium: ["Follow-up call within 7 days", "Check discharge instructions are understood"],
  Low: ["Routine discharge instructions"] };
const LVL_TXT = { High: "Follow up", Medium: "Watch", Low: "Routine" };
const FILTERS = [["all", "All"], ["High", "Follow up"], ["Medium", "Watch"], ["Low", "Routine"], ["bounce", "Returned before"], ["frequent", "3+ stays"]];
const ICONS = { critical: "!", warning: "▲", info: "i" };
let CL = { rows: [], stats: null, filter: "all", q: "", hide: false, reviewed: new Set(), limit: 60 };
const q0 = () => CL.q.trim() || CL.hide;
const mult = (r, overall) => (r / overall).toFixed(1).replace(/\.0$/, "") + "×";
try { CL.reviewed = new Set(JSON.parse(localStorage.getItem("reviewed") || "[]")); } catch (e) { }
const fmtAge = a => (a ? String(a).replace(/\[(\d+)-(\d+)\)/, "$1–$2 yrs") : "");
const rid = r => String(r.encounter_id ?? "row" + r.row);
const esc = t => String(t).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

async function scoreList(csv, demo) {
  $("#cl-list").innerHTML = skeleton() + skeleton() + skeleton();
  $("#cl-alerts").innerHTML = ""; $("#cl-demo").hidden = !demo;
  try {
    const [wl, stats] = await Promise.all([api("/api/v1/worklist", { csv }), CL.stats ? Promise.resolve(CL.stats) : api("/api/v1/level_stats")]);
    CL.stats = stats; CL.wl = wl; CL.rows = wl.rows; CL.filter = "all"; CL.limit = 60;
    renderAlerts(); renderSummary(); renderFilters(); renderCapacity(); renderList();
    if (QS.get('open') && CL.rows.length) openPatient(CL.rows[+QS.get('open') - 1 || 0].row);
    $("#cl-meaning").innerHTML = ["High", "Medium", "Low"].map(l => `<b>${LVL_TXT[l]}</b>: about ${Math.round(stats.levels[l].returned * 100)} in 100 patients came back`).join("; ") + `; for all patients, about ${Math.round(stats.overall * 100)} in 100.`;
  } catch (e) { $("#cl-list").innerHTML = `<div class="note error">Could not score this list: ${esc(e.message)}</div>`; }
}
function renderAlerts() {
  const dismissed = new Set(JSON.parse(sessionStorage.getItem("dismissed") || "[]"));
  const al = CL.wl.alerts.filter(a => !dismissed.has(a.id) && a.id !== "caution");
  const one = a => `<div class="alert ${a.severity}" role="${a.severity === "critical" ? "alert" : "status"}">
    <span class="aic" aria-hidden="true">${ICONS[a.severity]}</span>
    <div class="atx"><b>${esc(a.title)}</b><p>${esc(a.detail)}</p></div>
    <div class="aact">${a.filter ? `<button class="btn small-btn" data-filter="${a.filter}">Show these patients</button>` : ""}<button class="x" data-dismiss="${a.id}" aria-label="Dismiss">✕</button></div></div>`;
  const main = al.filter(a => a.severity === "critical"), rest = al.filter(a => a.severity !== "critical");
  $("#cl-alerts").innerHTML = main.map(one).join("") + (rest.length ? `<details class="card more-notes"><summary>${rest.length} other note${rest.length > 1 ? "s" : ""} about this list</summary>${rest.map(one).join("")}</details>` : "");
}
function renderSummary() {
  const s = CL.wl.summary, st = CL.stats.levels;
  const card = (cls, big, label, sub) => `<div class="lc ${cls}"><b>${big}</b><span>${label}</span><small>${sub}</small></div>`;
  $("#cl-summary").innerHTML = card("High", s.high, "Follow up", `of ${s.scored} discharges · about ${Math.round(st.High.returned * 100)} in 100 like this came back`) +
    card("Medium", s.medium, "Watch", `about ${Math.round(st.Medium.returned * 100)} in 100 came back`) +
    card("Low", s.low, "Routine", `about ${Math.round(st.Low.returned * 100)} in 100 came back`);
}
function renderCapacity() {
  const cap = Math.max(1, Math.min(+$("#cl-cap").value || 1, CL.rows.length)), share = cap / CL.rows.length, cv = CL.stats.curve || [];
  let lo = { share: 0, returned: CL.stats.overall, caught: 0 }, hi = cv[cv.length - 1];
  for (const c of cv) { if (c.share >= share) { hi = c; break; } lo = c; }
  const t = hi.share === lo.share ? 1 : Math.min(1, (share - lo.share) / (hi.share - lo.share)), ret = lo.returned + (hi.returned - lo.returned) * t, caught = lo.caught + (hi.caught - lo.caught) * t;
  $("#cl-cap-note").innerHTML = share > 0.5 ? " That is more than half the list." : ` Following up the top ${cap} (${Math.round(share * 100)}% of this list): in past data about <b>${Math.round(ret * 100)} in 100</b> such patients came back, and this reaches about <b>${Math.round(caught * 100)}%</b> of all returns.`;
}
function renderFilters() {
  $("#cl-filters").innerHTML = FILTERS.map(([k, l]) => `<button class="chip-btn ${CL.filter === k ? "on" : ""}" data-filter="${k}" aria-pressed="${CL.filter === k}">${l}</button>`).join("");
}
function visibleRows() {
  const f = CL.filter, q = CL.q.trim();
  return CL.rows.filter(r => (f === "all" || (["High", "Medium", "Low"].includes(f) ? r.level === f : r.flags.some(x => x.code === f))) &&
    (!q || rid(r).includes(q)) && !(CL.hide && CL.reviewed.has(rid(r))));
}
const FLAG_KEYS = { bounce: ["prior_bounce", "prev_was_bounce"], frequent: ["number_inpatient"], emergency: ["number_emergency"], meds: ["num_medications"], longstay: ["time_in_hospital"], a1c: ["A1Cresult_>8"] };
function extraFlags(r) {   // attention flags that are not already shown as one of the top reasons
  const shown = new Set(r.factors.slice(0, 3).map(f => f.key));
  return r.flags.filter(x => !(FLAG_KEYS[x.code] || []).some(k => shown.has(k)));
}
function reasonChips(r, k) {
  return r.factors.slice(0, k).map(f => `<span class="why ${f.effect > 0 ? "up" : "dn"}" title="${f.effect > 0 ? "raises" : "lowers"} the estimated risk">${f.effect > 0 ? "↑" : "↓"} ${esc(plainFactor(f.key, f.value))}</span>`).join("");
}
function renderList() {
  const rows = visibleRows(), shown = rows.slice(0, CL.limit);
  $("#cl-count").textContent = `${rows.length} patient${rows.length === 1 ? "" : "s"} shown` + (rows.length > shown.length ? `, highest risk first (showing ${shown.length})` : ", highest risk first") +
    ` · ${[...CL.reviewed].filter(id => CL.rows.some(r => rid(r) === id && r.flag)).length} of ${CL.wl.summary.flagged} follow-up patients reviewed · reviewed ticks are saved in this browser only`;
  const cap = Math.max(1, +$("#cl-cap").value || 1);
  $("#cl-list").innerHTML = shown.length ? shown.map(r => {
    const done = CL.reviewed.has(rid(r)), f = r.facts || {};
    return (CL.filter === "all" && !q0() && r.rank === cap + 1 ? `<div class="capline">Your team's capacity ends above this line (${cap} follow-ups)</div>` : "") + `<article class="pt ${r.level} ${done ? "done" : ""}" tabindex="0" data-open="${r.row}" aria-label="Encounter ${esc(rid(r))}, ${LVL_TXT[r.level]}">
      <div class="pt-rank">${r.rank}</div>
      <div class="pt-risk"><b>${Math.round(r.risk * 100)}%</b><span class="pill ${r.level}">${LVL_TXT[r.level]}</span></div>
      <div class="pt-main"><div class="pt-id">Encounter ${esc(r.encounter_id ?? r.row)} <span class="muted">· ${fmtAge(r.age)} · ${esc(r.gender ?? "")}</span></div>
        <div class="pt-facts">${plural(f.number_inpatient ?? 0, "inpatient stay")} past year · ${plural(f.num_medications ?? 0, "medication")} · ${f.time_in_hospital ?? "?"}-day stay</div>
        <div class="whys">${reasonChips(r, 2)}</div>
</div>
      <label class="rev" data-stop><input type="checkbox" data-review="${esc(rid(r))}" ${done ? "checked" : ""}> Reviewed</label>
    </article>`; }).join("") + (rows.length > shown.length ? `<button class="btn ghost" id="cl-more">Show ${Math.min(60, rows.length - shown.length)} more</button>` : "") : `<div class="empty">No patients match this filter.</div>`;
}
function openPatient(row) {
  const r = CL.rows.find(x => String(x.row) === String(row)); if (!r) return;
  const st = CL.stats.levels[r.level], col = { High: "#e07a5f", Medium: "#e3b341", Low: "#3aa987" }[r.level], f = r.facts || {};
  const mx = Math.max(...r.factors.map(x => Math.abs(x.effect)));
  $("#dr-body").innerHTML = `<span class="eyebrow dark">Encounter ${esc(r.encounter_id ?? r.row)}</span>
    <h2>${fmtAge(r.age)} · ${esc(r.gender ?? "")}</h2>
    <div class="riskhead"><div class="ring" style="--p:${Math.min(100, r.risk * 250).toFixed(1)};--c:${col}"><div><span><b>${mult(r.risk, CL.stats.overall)}</b><small>average</small></span></div></div>
      <div><span class="pill ${r.level}">${LVL_TXT[r.level]}</span>
      <p style="margin-top:8px">About <b>${mult(r.risk, CL.stats.overall)} the average</b> risk of returning within 30 days (model score ${(r.risk * 100).toFixed(0)}%).<br>
      Of past patients with this status, <b>about ${Math.round(st.returned * 100)} in 100</b> actually came back, against ${Math.round(CL.stats.overall * 100)} in 100 overall. The status is the better guide than the single score.</p></div></div>
    ${r.flags.length ? `<h3>Attention flags</h3><div class="pflags">${r.flags.map(x => `<span class="pf ${x.severity}">⚑ ${esc(x.label)}</span>`).join("")}</div>` : ""}
    <h3>Suggested follow-up <span class="muted small" style="text-transform:none;letter-spacing:0">(adapt to your protocol)</span></h3>
    <ul class="actions">${ACTIONS[r.level].map(a => `<li>${a}</li>`).join("")}</ul>
    <h3>Why this score</h3>
    ${r.factors.map(x => `<div class="fac2"><span>${esc(plainFactor(x.key, x.value))}</span><div class="bar"><i class="${x.effect > 0 ? "up" : "dn"}" style="width:${(Math.abs(x.effect) / mx * 50).toFixed(1)}%"></i></div><span class="v ${x.effect > 0 ? "up" : "dn"}">${x.effect > 0 ? "raises" : "lowers"}</span></div>`).join("")}
    <h3>From the record</h3>
    <div class="kv"><div><span>Inpatient stays (past year)</span><b>${f.number_inpatient ?? "–"}</b></div><div><span>Emergency visits</span><b>${f.number_emergency ?? "–"}</b></div>
      <div><span>Medications</span><b>${f.num_medications ?? "–"}</b></div><div><span>Diagnoses</span><b>${f.number_diagnoses ?? "–"}</b></div>
      <div><span>Days in hospital</span><b>${f.time_in_hospital ?? "–"}</b></div><div><span>Discharged to</span><b>${esc(DISPO[f.discharge_disposition_id] || f.discharge_disposition_id || "–")}</b></div>
      <div><span>Earlier 30-day returns</span><b>${f.prior_bounce ?? 0}</b></div><div><span>HbA1c</span><b>${esc(f.A1Cresult ?? "–")}</b></div></div>
    <label class="rev big"><input type="checkbox" data-review="${esc(rid(r))}" ${CL.reviewed.has(rid(r)) ? "checked" : ""}> Mark as reviewed</label>
    <p class="muted small">This estimate cannot see home situation, discharge notes or follow-up arrangements. Research demonstration, not a clinical tool.</p>`;
  LAST_FOCUS = document.activeElement; $("#drawer").hidden = false; document.body.classList.add("noscroll"); $("#drawer .close").focus();
}
let LAST_FOCUS = null;
function closePatient() { $("#drawer").hidden = true; document.body.classList.remove("noscroll"); if (LAST_FOCUS && LAST_FOCUS.focus) LAST_FOCUS.focus(); }
function toggleReview(id, on) {
  on ? CL.reviewed.add(id) : CL.reviewed.delete(id);
  try { localStorage.setItem("reviewed", JSON.stringify([...CL.reviewed])); } catch (e) { }
  renderList(); $$(`[data-review="${CSS.escape(id)}"]`).forEach(x => x.checked = on);
}
function loadClinic() {
  const c = $("#clinic");
  c.addEventListener("click", e => {
    const fb = e.target.closest("[data-filter]"); if (fb) { CL.filter = fb.dataset.filter; CL.limit = 60; renderFilters(); renderList(); if (fb.classList.contains("small-btn")) $("#cl-list").scrollIntoView({ behavior: "smooth", block: "start" }); return; }
    const d = e.target.closest("[data-dismiss]"); if (d) { const ds = JSON.parse(sessionStorage.getItem("dismissed") || "[]"); ds.push(d.dataset.dismiss); sessionStorage.setItem("dismissed", JSON.stringify(ds)); renderAlerts(); return; }
    if (e.target.closest("[data-stop]")) return;
    const o = e.target.closest("[data-open]"); if (o) openPatient(o.dataset.open);
  });
  c.addEventListener("keydown", e => { if (e.key === "Enter" && e.target.matches("[data-open]")) openPatient(e.target.dataset.open); });
  document.addEventListener("change", e => { const r = e.target.closest("[data-review]"); if (r) toggleReview(r.dataset.review, r.checked); });
  $("#drawer").addEventListener("click", e => { if (e.target.closest("[data-close]")) closePatient(); });
  document.addEventListener("keydown", e => {
    if ($("#drawer").hidden) return;
    if (e.key === "Escape") return closePatient();
    if (e.key === "Tab") { const f = $$("#drawer button, #drawer input, #drawer [href]").filter(x => !x.disabled); if (!f.length) return;
      const a = f[0], z = f[f.length - 1];
      if (e.shiftKey && document.activeElement === a) { e.preventDefault(); z.focus(); } else if (!e.shiftKey && document.activeElement === z) { e.preventDefault(); a.focus(); } }
  });
  c.addEventListener("click", e => { if (e.target.closest("#cl-more")) { CL.limit += 60; renderList(); } });
  $("#cl-template").onclick = e => { e.preventDefault(); api("/api/v1/sample?n=3").then(s => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([s.csv], { type: "text/csv" })); a.download = "worklist_template.csv"; a.click(); }); };
  $("#cl-cap").oninput = () => { renderCapacity(); renderList(); };
  $("#cl-search").oninput = e => { CL.q = e.target.value; CL.limit = 60; renderList(); };
  $("#cl-hide").onchange = e => { CL.hide = e.target.checked; renderList(); };
  $("#cl-file").onchange = e => { const f = e.target.files[0]; if (f) f.text().then(t => scoreList(t, false)); };
  $("#cl-dl").onclick = () => {
    const rows = [["rank", "encounter_id", "risk", "level", "flagged", "reviewed", "main_reasons"], ...visibleRows().map(r => [r.rank, r.encounter_id ?? "", r.risk.toFixed(4), r.level, r.flag, CL.reviewed.has(rid(r)),
      '"' + r.factors.slice(0, 3).map(f => plainFactor(f.key, f.value)).join("; ") + '"'])];
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([rows.map(r => r.join(",")).join("\n")], { type: "text/csv" })); a.download = "worklist.csv"; a.click();
  };
  api("/api/v1/sample?n=300").then(s => scoreList(s.csv, true));
}

const cu = e => ({ "<": "&lt;" });
async function loadLocal() {
  api("/results/temporal_check.json").then(t => {
    const a = t.time_ordered, b = t.random_split, o = x => Math.round(x * 100);
    $("#lc-time").innerHTML = `<p>We trained on the earliest 70% of patients and tested on the latest 15% (order taken from encounter IDs), then compared with the normal random split.</p>
      <div class="tablewrap"><table><thead><tr><th></th><th class="num">Random split</th><th class="num">Later patients</th></tr></thead><tbody>
      <tr><td>Ranking quality (ROC-AUC)</td><td class="num">${f3(b.roc_auc)}</td><td class="num"><b>${f3(a.roc_auc)}</b></td></tr>
      <tr><td>Patients who really returned</td><td class="num">${pc(b.base_rate)}</td><td class="num"><b>${pc(a.base_rate)}</b></td></tr>
      <tr><td>Average predicted risk</td><td class="num">${pc(b.mean_predicted)}</td><td class="num"><b>${pc(a.mean_predicted)}</b></td></tr>
      <tr><td>Returns caught by the follow-up list</td><td class="num">${o(b.recall)} in 100</td><td class="num"><b>${o(a.recall)} in 100</b></td></tr></tbody></table></div>
      <p>The model ranks later patients a little worse and over-predicts their risk, which is why you should check and recalibrate on your own recent data. Caveat: encounter ID is only a proxy for date.</p>`;
  }).catch(() => { $("#lc-time").textContent = "Not available."; });
  const run = async csv => {
    $("#lc-out").innerHTML = skeleton();
    try { drawLocal(await api("/api/v1/validate", { csv })); } catch (e) { let m = e.message; try { m = JSON.parse(m).error; } catch (x) { } $("#lc-out").innerHTML = `<div class="note error">${esc(m)}</div>`; }
  };
  $("#lc-file").onchange = e => { const f = e.target.files[0]; if (f) f.text().then(run); };
  $("#lc-demo").onclick = async () => { const s = await api("/api/v1/sample?n=500&labelled=1"); run(s.csv); };
  $("#lc-template").onclick = async e => { e.preventDefault(); const s = await api("/api/v1/sample?n=3&labelled=1"); const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([s.csv], { type: "text/csv" })); a.download = "validation_template.csv"; a.click(); };
}
function drawLocal(r) {
  if (r.too_small) { $("#lc-out").innerHTML = `<div class="note">${esc(r.message)}</div>`; return; }
  const rc = r.recalibration, o = x => Math.round(x * 100);
  const better = r.recalibration && r.recalibration.brier_after_cv < r.recalibration.brier_before - 0.0005;
  $("#lc-out").innerHTML = `<div class="card"><h2>2. What we found on ${r.rows_used} of your discharges</h2><p>${esc(r.message)}</p>
    <div class="lvl-cards" style="grid-template-columns:repeat(4,1fr)">
      <div class="lc flag"><b>${f2(r.roc_auc)}</b><span>Ranking quality</span><small>ROC-AUC (0.5 = coin flip)</small></div>
      <div class="lc flag"><b>${pc(r.observed_rate)}</b><span>Really returned</span><small>model expected ${pc(r.mean_predicted)}</small></div>
      <div class="lc flag"><b>${o(r.recall)}</b><span>Returns caught, of 100</span><small>flagging ${pc(r.flagged)} of patients</small></div>
      <div class="lc flag"><b>${o(r.precision)}</b><span>Flags that were right, of 100</span><small>at the ${pc(r.threshold)} cut-off</small></div></div>
    <h3>Predicted vs. actual, lowest to highest risk fifth</h3>
    <div class="tablewrap"><table><thead><tr><th>Group</th><th class="num">Patients</th><th class="num">Predicted</th><th class="num">Actually returned</th></tr></thead><tbody>${r.calibration.map(c => `<tr><td>Fifth ${c.bin}</td><td class="num">${c.n}</td><td class="num">${pc(c.predicted)}</td><td class="num">${pc(c.observed)}</td></tr>`).join("")}</tbody></table></div></div>
    ${rc && !better ? `<div class="card"><h2>3. Do the scores need adjusting?</h2><p><b>No.</b> Fitting an adjustment on your data does not reduce the average error (Brier ${f3(rc.brier_before)} before, ${f3(rc.brier_after_cv)} after), so keep the scores and the ${pc(r.threshold)} cut-off as they are.</p></div>` : ""}
    ${rc && better ? `<div class="card"><h2>3. Adjust the scores to your hospital</h2><p>Fitted on your data: <b>adjusted score = sigmoid(${f2(rc.slope)} × log-odds + ${f2(rc.intercept)})</b>. On held-out folds, average error (Brier) goes from ${f3(rc.brier_before)} to ${f3(rc.brier_after_cv)}. Your equivalent follow-up cut-off is <b>${pc(rc.new_threshold)}</b> instead of ${pc(r.threshold)}.</p></div>` : `<div class="note">Add 300+ patients with 30+ readmissions to see a recalibration.</div>`}
    ${r.subgroups && r.subgroups.length ? `<div class="card"><h2>4. Who gets missed?</h2><div class="tablewrap"><table><thead><tr><th>Group</th><th class="num">Patients</th><th class="num">Flagged</th><th class="num">Returns missed</th></tr></thead><tbody>${r.subgroups.map(s => `<tr><td>${esc(s.attribute)}: ${esc(s.group)}</td><td class="num">${s.n}</td><td class="num">${pc(s.flagged)}</td><td class="num">${pc(s.missed)}</td></tr>`).join("")}</tbody></table></div><p class="muted small">Groups with fewer than 50 patients or 5 returns are left out; small groups are noisy.</p></div>` : ""}`;
}
const loaders = { local: loadLocal, repro: loadRepro, compare: loadCompare, extension: loadExt, fairness: loadFair, live: loadLive, risk: loadRisk, v2: loadV2, clinic: loadClinic };
api("/api/v1/model").then(m => { $("#safety-model").textContent = `Scored by model ${m.version} · trained on 1999–2008 US hospital data · the demo list is not real patients.`; }).catch(() => { });
loadOverview();
const QS = new URLSearchParams(location.search);
if (QS.get('anim') === '0') { document.documentElement.classList.add('noanim'); Chart.defaults.animation = false; }
openTab(TITLES[QS.get('tab')] ? QS.get('tab') : 'clinic');

// Phase I final presentation: split-panel template (title panel left, content right) with website screenshots.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const SKILL = "C:/Users/tanus/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/local-agent-mode-sessions/skills-plugin/bf526c5c-f845-42c5-9764-c73f47446df3/bbe04cca-77cb-40f0-9da1-e23daebaa93b/skills/pptx";
const { applyTheme } = require(SKILL + "/scripts/apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const R = (f) => path.join(ROOT, "results", f);
const IMG = (f) => path.join(ROOT, "deck_assets", f);
const A = JSON.parse(fs.readFileSync(R("expA_reproduction.json")));
const V3 = JSON.parse(fs.readFileSync(R("improvement_v3.json")));
const DD = JSON.parse(fs.readFileSync(R("deck_data.json")));
const SZ = JSON.parse(fs.readFileSync(IMG("sizes.json")));
const lines = (f) => fs.readFileSync(R(f), "utf8").trim().split(/\r?\n/);
const shapTop = lines("shap_top15.csv").slice(1).map(l => l.split(","));
function csv(f) { const [h, ...rows] = lines(f); const cols = h.split(","); return rows.map(r => Object.fromEntries(r.split(",").map((v, i) => [cols[i], isNaN(+v) || v === "" ? v : +v]))); }
const B = csv("expB_imbalance.csv"), F = csv("expB_fairness_levels.csv");
const f2 = (x) => (+x).toFixed(2), f3 = (x) => (+x).toFixed(3), pct = (x) => (100 * x).toFixed(0) + "%";
const get = (m, s) => B.find(r => r.model === m && r.strategy === s);
const lvl = (m, s, g, l) => F.find(r => r.model === m && r.strategy === s && r.group === g && r.level === l);
const sg = (x) => (x >= 0 ? "+" : "") + f3(x);

// ---- palette: light content area, deep-navy side panel
const PANEL = "0E2A43", PANEL2 = "163A5A", BGC = "F4F7FA", CARD = "FFFFFF", LINE = "DDE5EC", INK = "13233A", SOFT = "3A4A5F", MUTC = "5C6B7A";
const TEAL = "1F7A8C", MINT = "5ED6C8", CORAL = "E07A5F", AMB = "E3A21A", SKY = "4C8BC4", NAVY = "1B2A41", TINT = "E6F2F4";

const THEME = {
  name: "Readmission Phase I Split", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "13233A", lt1: "FFFFFF", dk2: "0E2A43", lt2: "F4F7FA", accent1: "1F7A8C", accent2: "E07A5F", accent3: "E3A21A", accent4: "4C8BC4", accent5: "5C6B7A", accent6: "5ED6C8", hlink: "1F7A8C", folHlink: "5C6B7A" },
};
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: "Cambria", bodyFontFace: "Calibri" };
pres.title = "Readmission Risk Prediction for Diabetic Inpatients: Phase I Final Presentation";
["Opening", "Problem and gap", "Method and setup", "Results", "System", "Close"].forEach(t => pres.addSection({ title: t }));

const PW = 3.45, CX = 3.85, CW = 9.0, TOP = 0.45, BOT = 6.95;

pres.defineSlideMaster({
  title: "SPLIT", background: { color: BGC },
  slideNumber: { x: 12.3, y: 7.08, w: 0.55, h: 0.28, fontSize: 10.5, color: MUTC, align: "right" },
  objects: [
    { rect: { x: 0, y: 0, w: PW, h: 7.5, fill: { color: PANEL } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 2.1, w: 2.5, h: 2.5, fontFace: "Cambria", fontSize: 27, bold: true, color: "FFFFFF", valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({ title: "BLANK", background: { color: BGC } });

const txt = (s, t, o) => s.addText(t, Object.assign({ isTextBox: true, margin: 0, fontFace: "Calibri", color: INK, valign: "top" }, o));
const card = (s, x, y, w, h, fill, line) => s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.09, fill: { color: fill || CARD }, line: { color: line || LINE, width: 0.9 } });
const bullets = (arr) => arr.map((t, k) => ({ text: t, options: { bullet: true, breakLine: k < arr.length - 1 } }));
const head = (s, t, x, y, w, col) => txt(s, t, { x, y, w, h: 0.4, fontFace: "Cambria", fontSize: 17, bold: true, color: col || TEAL });

function pic(s, name, x, y, o) {            // framed screenshot; give w or h
  const [pw, ph] = SZ[name]; let w = o.w, h = o.h;
  if (w && !h) h = w * ph / pw; else if (h && !w) w = h * pw / ph;
  card(s, x - 0.05, y - 0.05, w + 0.1, h + 0.1, "FFFFFF", LINE);
  s.addImage({ path: IMG(name + ".png"), x, y, w, h, altText: o.alt || name });
  return { w, h };
}
function content(num, chip, title, key, notes) {
  const s = pres.addSlide({ masterName: "SPLIT", sectionTitle: chip.sec });
  txt(s, chip.label, { x: 0.5, y: 0.5, w: 2.6, h: 0.3, fontSize: 12, bold: true, color: MINT, charSpacing: 2 });
  txt(s, String(num).padStart(2, "0"), { x: 0.5, y: 0.85, w: 2.6, h: 1.1, fontFace: "Cambria", fontSize: 66, bold: true, color: "2B5D84" });
  s.addText(title, { placeholder: "title" });
  txt(s, "KEY POINT", { x: 0.5, y: 4.85, w: 2.5, h: 0.28, fontSize: 11, bold: true, color: MINT, charSpacing: 2 });
  txt(s, key, { x: 0.5, y: 5.17, w: 2.55, h: 1.55, fontSize: 14.5, color: "DCE8F2" });
  txt(s, "Applied AI  ·  Group 3  ·  Phase I", { x: 0.5, y: 7.05, w: 2.8, h: 0.28, fontSize: 10, color: "7E9AB3" });
  if (notes) s.addNotes(notes);
  return s;
}
function table(s, rows, o) {
  const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: PANEL }, fontSize: o.fs || 13 } });
  const body = rows.slice(1).map((r, i) => r.map(c => {
    const opt = typeof c === "object" ? c : { text: String(c) };
    return { text: opt.text, options: Object.assign({ fontSize: o.fs || 13, color: INK, fill: { color: i % 2 ? "EEF3F7" : "FFFFFF" } }, opt.options || {}) };
  }));
  s.addTable([rows[0].map(hdr), ...body], Object.assign({ fontFace: "Calibri", border: { type: "solid", color: LINE, pt: 0.75 }, valign: "middle", margin: [0.04, 0.1, 0.04, 0.1] }, o));
}
const lchart = (o) => Object.assign({ catAxisLabelColor: SOFT, valAxisLabelColor: MUTC, legendColor: SOFT, dataLabelColor: INK, valGridLine: { color: "E3E8EC", size: 0.5 }, catGridLine: { style: "none" },
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt" }, o);
const callout = (s, runs, x, y, w, h, fs) => { card(s, x, y, w, h, TINT, "BFDDE2"); txt(s, runs, { x: x + 0.22, y, w: w - 0.44, h, fontSize: fs || 14.5, valign: "middle" }); };
const SEC = { pg: { sec: "Problem and gap", label: "PROBLEM & GAP" }, ms: { sec: "Method and setup", label: "METHOD & SETUP" }, rs: { sec: "Results", label: "RESULTS" }, sy: { sec: "System", label: "SYSTEM" }, cl: { sec: "Close", label: "CLOSE" } };

// ------------------------------------------------------------------ 1 Title
{
  const s = pres.addSlide({ masterName: "BLANK", sectionTitle: "Opening" });
  s.addShape(pres.ShapeType.rect, { x: 0, y: 0, w: 7.5, h: 7.5, fill: { color: PANEL }, line: { color: PANEL } });
  txt(s, "APPLIED AI  ·  PHASE I FINAL PRESENTATION  ·  GROUP 3", { x: 0.7, y: 0.7, w: 6.5, h: 0.3, fontSize: 12, bold: true, color: MINT, charSpacing: 2 });
  txt(s, "Readmission Risk Prediction for Diabetic Inpatients", { x: 0.7, y: 1.45, w: 6.3, h: 2.5, fontFace: "Cambria", fontSize: 38, bold: true, color: "FFFFFF" });
  txt(s, "Reproducing a published model, testing who gets flagged, and turning it into a clinician-ready demo", { x: 0.7, y: 4.1, w: 6.2, h: 1.2, fontFace: "Cambria", fontSize: 19, color: "BFD3E4" });
  txt(s, [{ text: "Gavinnolla Tanusree Reddy  ·  Venu Gopal Reddy Jakku", options: { breakLine: true } }, { text: "Mohammad Riyaz  ·  Rohith Nelluri  ·  Arya Rajeshkumar Chauhan" }],
    { x: 0.7, y: 5.75, w: 6.6, h: 0.8, fontSize: 14.5, color: "FFFFFF", paraSpaceAfter: 4 });
  txt(s, "Healthcare · Applied AI  |  UCI Diabetes 130-US Hospitals (1999–2008)", { x: 0.7, y: 6.85, w: 6.6, h: 0.3, fontSize: 11.5, color: "7E9AB3" });
  const p = pic(s, "sc_alerts", 7.95, 0.6, { w: 4.85, alt: "Clinician worklist from the web interface" });
  [["0.680", "ROC-AUC, model v3", TEAL], ["2% → 58%", "recall, class weighting", CORAL], ["0", "patients shared by train and test", AMB]].forEach(([v, l, col], i) => {
    const x = 7.9 + i * 1.65;
    card(s, x, 4.75, 1.55, 1.55);
    txt(s, v, { x, y: 4.85, w: 1.55, h: 0.55, fontFace: "Cambria", fontSize: i === 1 ? 17 : 23, bold: true, color: col, align: "center", valign: "middle" });
    txt(s, l, { x: x + 0.1, y: 5.45, w: 1.35, h: 0.75, fontSize: 11.5, color: MUTC, align: "center" });
  });
  txt(s, "The web interface we built (public data, research demonstration)", { x: 7.95, y: 6.5, w: 4.9, h: 0.3, fontSize: 11, italic: true, color: MUTC });
  s.addNotes("[~0:20] Introduce the team and the one-line story: we rebuilt a published readmission model, found its evaluation was slightly optimistic, showed that the warning threshold (not the algorithm) decides who gets flagged, and built a working clinician-facing demo (the screenshot on the right is our web interface). Public UCI data was used because credentialed MIMIC-IV access was not available; the notes and CMS-style label work moves to Phase II. Per instructor feedback, '30-Day' was dropped from the title, we no longer call any label 'CMS-faithful', the model list was reduced, and features are limited to what is known at discharge. Each member should be ready to state their own contribution.");
}

// ------------------------------------------------------------------ 2 Problem and gap (compact)
{
  const s = content(2, SEC.pg, "Problem and research gap", "Background in one slide. Intended use only: not validated with clinicians. The gap we test: how the threshold changes who is flagged.",
    "[~0:45, keep this short: the emphasis is on our implementation and results] About 11% of diabetic inpatient encounters in our data end in readmission within 30 days, and the rate climbs with prior inpatient stays: 8.6% with none, 26.4% with three or more. The intended use case, not an established finding, is a discharge-time risk estimate that could help care teams decide where limited follow-up goes; we have not validated that need with clinicians. Five papers: P1 is the baseline we reproduce. P2, P3 and P5 disagree on whether clinical notes help; that needs MIMIC-IV and is Phase II. P4 supplies fairness metrics. The gap we test in Phase I with public data: P1 flags almost no readmitted patients at the default threshold and never separates patients across train and test, so we test how imbalance handling and the threshold change recall and subgroup errors under a patient-level split.");
  card(s, CX, TOP, 2.2, 2.6);
  txt(s, pct(A.cohort.prevalence), { x: CX, y: TOP + 0.15, w: 2.2, h: 1.1, fontFace: "Cambria", fontSize: 54, bold: true, color: TEAL, align: "center", valign: "middle" });
  txt(s, "of diabetic stays end in a return within 30 days", { x: CX + 0.2, y: TOP + 1.3, w: 1.8, h: 0.8, fontSize: 12, color: SOFT, align: "center" });
  txt(s, `${A.cohort.after_exclusions.toLocaleString()} stays`, { x: CX, y: TOP + 2.15, w: 2.2, h: 0.3, fontSize: 10.5, color: MUTC, align: "center" });
  card(s, CX + 2.35, TOP, 6.65, 2.6);
  txt(s, "Readmission rate by inpatient stays in the past year", { x: CX + 2.55, y: TOP + 0.1, w: 6.3, h: 0.3, fontFace: "Cambria", fontSize: 13.5, bold: true });
  s.addChart(pres.charts.BAR, [{ name: "Readmitted < 30 days", labels: ["None", "1 stay", "2 stays", "3+ stays"], values: DD.by_prior.map(d => +(d.rate * 100).toFixed(1)) }], lchart({
    x: CX + 2.4, y: TOP + 0.4, w: 6.55, h: 2.15, barDir: "col", chartColors: [TEAL, TEAL, AMB, CORAL], showLegend: false, showValue: true, dataLabelFormatCode: '0.0"%"', dataLabelFontSize: 12, dataLabelPosition: "outEnd",
    catAxisLabelFontSize: 11, valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 32, valGridLine: { style: "none" } }));
  table(s, [
    ["Paper", "Key finding", "Gap"],
    ["P1  Emi-Johnson & Nkrumah 2025", "LR/RF/XGBoost/DNN + SHAP: AUC 0.667, positive-class F1 0.03 to 0.16", "Random split; no subgroups"],
    ["P2  Almeida et al. 2025", "GraphSAGE + notes: AUROC 0.727 vs 0.673", "No fairness check"],
    ["P3  CMS-measure preprint", "CMS-style label: text adds only +0.001 AUC", "Contradicts P2"],
    ["P4  Wang et al. 2024", "Risk scores over-flag disadvantaged groups", "Claims data; no ML"],
    ["P5  Ketabi et al. 2025", "TabNet + Longformer: +4.12% AUROC", "Needs discharge notes"],
  ], { x: CX, y: TOP + 2.8, w: CW, colW: [2.6, 4.2, 2.2], fs: 11, rowH: 0.4 });
  callout(s, [{ text: "Gap tested in Phase I: ", options: { bold: true, color: TEAL } }, { text: "how class weighting, SMOTE and the threshold change recall and subgroup errors under a patient-level split. " },
    { text: "Text fusion (P2, P3, P5) needs MIMIC-IV, so it moves to Phase II.", options: { italic: true, color: SOFT } }], CX, 5.95, CW, 1.0, 13);
}

// ------------------------------------------------------------------ 3 Implemented methodology and setup (compact)
{
  const c = A.cohort, sp = A.split;
  const s = content(3, SEC.ms, "Methodology and setup", "Same patient-level split, features and seed for every model and strategy.",
    "[~1:00, keep this short] The workflow we actually ran, in code/run_experiments.py and code/improve_v3.py: UCI data, cohort and features, a patient-level split, four reproduced models, four imbalance strategies, and evaluation with CIs and subgroup error rates. Then a stronger model v3 adds patient-history features (from earlier encounters only) and averages three gradient-boosted models. Changes from the proposal and P1, following instructor feedback: fewer models (GraphSAGE and contrastive pretraining dropped), no CMS-faithful label claim, only discharge-time information used, patient-level split, SMOTE and the threshold never see test data. The split puts every patient in exactly one set; we assert zero overlap in code and in a unit test.");
  const steps = [["Data", "UCI Diabetes 130-US Hospitals"], ["Features", "207 features; +4 history in v3"], ["Split", "70 / 15 / 15 by patient"], ["Models", "LR, RF, XGBoost, MLP; v3 ensemble"], ["Strategy", "none, class weight, SMOTE, threshold"], ["Evaluate", "AUC, PR-AUC, recall, F1, FNR/FPR, SHAP"]];
  const bw = 1.42, gx = 0.096;
  steps.forEach(([t, d], i) => {
    const x = CX + i * (bw + gx), hot = i === 3 || i === 4;
    card(s, x, TOP, bw, 1.35, hot ? TINT : CARD, hot ? "9CCFD6" : LINE);
    s.addShape(pres.ShapeType.ellipse, { x: x + 0.1, y: TOP + 0.1, w: 0.3, h: 0.3, fill: { color: hot ? TEAL : PANEL }, line: { color: hot ? TEAL : PANEL } });
    txt(s, String(i + 1), { x: x + 0.1, y: TOP + 0.1, w: 0.3, h: 0.3, fontSize: 11, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
    txt(s, t, { x: x + 0.46, y: TOP + 0.1, w: bw - 0.5, h: 0.3, fontFace: "Cambria", fontSize: 12.5, bold: true, valign: "middle" });
    txt(s, d, { x: x + 0.1, y: TOP + 0.5, w: bw - 0.2, h: 0.8, fontSize: 10.5, color: SOFT });
  });
  txt(s, `${c.after_exclusions.toLocaleString()} stays  ·  ${c.patients.toLocaleString()} patients  ·  ${c.n_features} features  ·  ${pct(c.prevalence)} readmitted within 30 days  ·  test set: ${sp.test_pos.toLocaleString()} readmissions`, { x: CX, y: 2.0, w: CW, h: 0.3, fontSize: 12.5, bold: true, color: TEAL });
  const tot = sp.train + sp.val + sp.test; let x = CX;
  [["Train", sp.train, TEAL], ["Val", sp.val, SKY], ["Test", sp.test, CORAL]].forEach(([n, v, col]) => {
    const w = CW * v / tot;
    card(s, x, 2.4, w - 0.05, 0.62, col, col);
    txt(s, `${n}  ${v.toLocaleString()}  (${pct(v / tot)})`, { x, y: 2.4, w: w - 0.05, h: 0.62, fontSize: 11, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
    x += w;
  });
  txt(s, "Patient-level split: no patient appears in more than one set (asserted in code and tested).", { x: CX, y: 3.08, w: CW, h: 0.28, fontSize: 11, color: MUTC });
  const cw = (CW - 0.4) / 3, y = 3.6, h = BOT - y;
  [["Implemented", ["LR, random forest, XGBoost, MLP (reproduction of P1)", "v3: tuned XGBoost + LightGBM + CatBoost average", "SHAP explanations"]],
   ["Experimental design", ["Strategies: none, class weight, SMOTE (train only), threshold tuned on validation", "Metrics: ROC-AUC with patient-bootstrap CI, PR-AUC, recall, F1, Brier, FNR/FPR by group"]],
   ["Changes vs. proposal", ["Fewer models: GraphSAGE and contrastive pretraining dropped", "Only discharge-time information used", "No \"CMS-faithful\" label claim (needs MIMIC-IV)"]]].forEach(([t, items], i) => {
    const xx = CX + i * (cw + 0.2);
    card(s, xx, y, cw, h);
    head(s, t, xx + 0.18, y + 0.12, cw - 0.36);
    txt(s, bullets(items), { x: xx + 0.18, y: y + 0.6, w: cw - 0.36, h: h - 0.7, fontSize: 11.5, paraSpaceAfter: 5 });
  });
}

// ------------------------------------------------------------------ 4 Reproduction
{
  const r = A.repro;
  const s = content(4, SEC.rs, "Reproducing the published baseline", "XGBoost lands within 0.013 AUC of the published 0.667.",
    "[~1:15, RUN THE DEMO: python code/run_experiments.py, Experiment A prints first; the screenshot is the Reproduction page of our web interface] We re-implemented the P1 pipeline from its published description; no code was released. Under P1's protocol (random 80/20 split of encounters, default threshold) XGBoost gives 0.680 vs published 0.667, and positive-class F1 at threshold 0.5 is 0.026 vs their reported 0.032. The MLP gives 0.654 vs their 0.579: P1 does not report layers, units or activations, so this gap is expected. Discrepancy reasons: P1 grid-searched and we used fixed hyperparameters, different feature encoding, a different random split. Important: 6,798 patients appear on both sides of an encounter-level split. A patient-level split lowered XGBoost AUC from 0.680 to 0.670; the bootstrap CI is about +/-0.017, so this is within noise but removes a real leakage risk. Note: P1's published AUC for LR and RF was not retained in our notes; fill it in from the paper.");
  const p = pic(s, "sc_repro", CX, TOP + 0.05, { w: 6.6, alt: "Reproduction page of the web interface" });
  const rx = CX + 6.6 + 0.3, rw = CX + CW - rx;
  callout(s, [{ text: "Reading the page: ", options: { bold: true, color: TEAL } }, { text: `navy bars are the published numbers, orange is our result under the paper's random split, teal is ours with a patient-level split (leakage removed: XGBoost ${f3(r.XGB.encounter_split.roc_auc)} → ${f3(r.XGB.patient_split.roc_auc)}).` }], rx, TOP, rw, p.h + 0.1, 11.5);
  const y2 = TOP + p.h + 0.35, h2 = BOT - y2, cw3 = (CW - 0.4) / 3;
  [[f3(r.XGB.encounter_split.f1), "XGBoost positive-class F1 at threshold 0.5 (paper: 0.032). The same recall collapse reproduces.", TEAL], ["6,798", "patients sit on both sides of the paper's split. A patient-level split lowers XGBoost AUC by " + f3(r.XGB.encounter_split.roc_auc - r.XGB.patient_split.roc_auc) + ".", CORAL], ["0.654 vs 0.579", "MLP gap: the paper gives no architecture or settings, so this is not a like-for-like test.", AMB]].forEach(([v, d, col], i) => {
    const x = CX + i * (cw3 + 0.2);
    card(s, x, y2, cw3, h2);
    txt(s, v, { x: x + 0.2, y: y2 + 0.15, w: cw3 - 0.4, h: 0.65, fontFace: "Cambria", fontSize: i === 2 ? 22 : 28, bold: true, color: col, valign: "middle" });
    txt(s, d, { x: x + 0.2, y: y2 + 0.9, w: cw3 - 0.4, h: h2 - 1.0, fontSize: 13, color: SOFT });
  });
}

// ------------------------------------------------------------------ 5 Comparative
{
  const s = content(5, SEC.rs, "Comparing the models", "Four models tie. History and an ensemble add +0.010 AUC: real but small.",
    "[~1:00] Same cohort, patient-level split, seed and metrics for every model. ROC-AUC sits between 0.658 and 0.670 with heavily overlapping bootstrap intervals, so we cannot rank LR, RF, XGBoost and MLP. At the default 0.5 threshold recall is 2% or lower for every model. Model v3 adds four patient-history features (earlier admissions, earlier 30-day returns, last stay was a bounce-back, earlier days in hospital; only information from EARLIER encounters) and averages tuned XGBoost, LightGBM and CatBoost: ROC-AUC 0.680, +0.010 over Phase I (95% CI 0.006 to 0.015) and +0.006 over v2. The ROC chart shows the two curves nearly overlap, which is the honest picture: PR-AUC does not change meaningfully (+0.002, CI includes zero) and the expected follow-up cost per patient did not improve, so the practical gain is small: the ceiling here is the data. SHAP on XGBoost: prior inpatient visits dominate, then discharge disposition, number of diagnoses, diagnosis group, age. Limits: one split and seed, 1999 to 2008 data, no notes.");
  const names = { LR: "Logistic regression", RF: "Random forest", XGB: "XGBoost", MLP: "MLP" };
  const rows = [["Model", "ROC-AUC", "PR-AUC", "Brier"]];
  ["LR", "RF", "XGB", "MLP"].forEach(m => { const p = A.repro[m].patient_split; rows.push([names[m], f3(p.roc_auc), f3(p.pr_auc), f3(p.brier)]); });
  const v = V3.v3, hl = { bold: true, color: TEAL, fill: { color: "D9EEF1" } };
  rows.push([{ text: "v3 (history + ensemble)", options: hl }, { text: f3(v.roc_auc), options: hl }, { text: f3(v.pr_auc), options: hl }, { text: f3(v.brier), options: hl }]);
  table(s, rows, { x: CX, y: TOP, w: 4.5, colW: [1.85, 0.95, 0.9, 0.8], fs: 12.5, rowH: 0.45 });
  const d = V3.delta_vs_phase1;
  callout(s, [{ text: "v3 vs. Phase I: ", options: { bold: true, color: TEAL } }, { text: `ROC-AUC ${sg(d.auc)} (95% CI ${f3(d.auc_ci[0])} to ${f3(d.auc_ci[1])}): real but small. PR-AUC ${sg(d.pr)} (CI includes zero). Expected follow-up cost unchanged.` }], CX, 3.35, 4.5, 1.65, 13);
  txt(s, `At 0.5 recall is at most ${pct(Math.max(...["LR", "RF", "XGB", "MLP"].map(m => A.repro[m].patient_split.recall)))}: about 89% accurate, yet it rarely flags a readmission.`, { x: CX, y: 5.2, w: 4.5, h: 0.7, fontSize: 12.5, color: SOFT });
  card(s, CX + 4.7, TOP, 4.3, 3.15);
  txt(s, "ROC curves, held-out patients", { x: CX + 4.9, y: TOP + 0.1, w: 3.9, h: 0.3, fontFace: "Cambria", fontSize: 14, bold: true });
  s.addChart(pres.charts.SCATTER, [
    { name: "FPR", values: DD.roc.fpr }, { name: `Phase I (${f3(DD.roc.phase1_auc)})`, values: DD.roc.phase1 }, { name: `v3 (${f3(DD.roc.v3_auc)})`, values: DD.roc.v3 }, { name: "Chance", values: DD.roc.fpr }], lchart({
    x: CX + 4.75, y: TOP + 0.4, w: 4.2, h: 2.7, chartColors: [CORAL, TEAL, "9AA5B1"], lineSize: 2, lineDataSymbol: "none", showLegend: true, legendPos: "b", legendFontSize: 10,
    valAxisMinVal: 0, valAxisMaxVal: 1, catAxisMinVal: 0, catAxisMaxVal: 1, valAxisLabelFontSize: 9, catAxisLabelFontSize: 9, valAxisLabelFormatCode: "0.0", catAxisLabelFormatCode: "0.0" }));
  card(s, CX + 4.7, TOP + 3.3, 4.3, BOT - TOP - 3.3);
  txt(s, "What drives XGBoost predictions", { x: CX + 4.9, y: TOP + 3.4, w: 3.9, h: 0.3, fontFace: "Cambria", fontSize: 14, bold: true });
  const top = shapTop.slice(0, 6).reverse();
  const nice = { number_inpatient: "Prior inpatient visits", discharge_disposition_id_1: "Discharged home", number_diagnoses: "Number of diagnoses", diag_1_Circulatory: "Primary dx: circulatory", age_num: "Age", payer_code_Unknown: "Payer unknown", num_medications: "Number of medications", discharge_disposition_id_22: "Disch. to rehab" };
  s.addChart(pres.charts.BAR, [{ name: "mean |SHAP|", labels: top.map(t => nice[t[0]] || t[0]), values: top.map(t => +(+t[1]).toFixed(3)) }], lchart({
    x: CX + 4.75, y: TOP + 3.72, w: 4.2, h: BOT - TOP - 3.8, barDir: "bar", chartColors: [TEAL], showLegend: false, showValue: true, dataLabelFormatCode: "0.00", dataLabelFontSize: 10,
    catAxisLabelFontSize: 10.5, valAxisHidden: true, valGridLine: { style: "none" } }));
  txt(s, "ROC curves nearly overlap: the honest picture of a small gain.", { x: CX, y: 6.05, w: 4.5, h: 0.5, fontSize: 12, italic: true, color: MUTC });
}

// ------------------------------------------------------------------ 6 Model improvement experiment
{
  const EX = JSON.parse(fs.readFileSync(R("explore_v3.json")));
  const fs_ = EX.feature_sets, mf = EX.model_families, d1 = V3.delta_vs_phase1, d2 = V3.delta_vs_v2;
  const s = content(6, SEC.rs, "Improvement experiment", "Better features and an ensemble add +0.010 AUC. Real, but the ceiling is the data.",
    "[~1:00] We asked: how far can better features and models push this data? Left chart: test ROC-AUC for XGBoost with different feature sets (same split and settings). Adding four patient-history features (earlier admissions, earlier 30-day returns, last stay was a bounce-back, earlier days in hospital; only from EARLIER encounters) gave +0.004; extra ratio features (medications per day and similar) gave nothing; we also tried target encoding of diagnoses, which collapsed the score to 0.56 because of leakage in our encoding, so we dropped it. Right chart: with the history features, XGBoost, LightGBM and CatBoost each reach about 0.678 to 0.680 and their average reaches 0.680. Versus Phase I: +0.010 (95% CI 0.006 to 0.015); versus v2 (tuned XGBoost, 0.675): +0.006. But PR-AUC does not change (CI includes zero) and the expected follow-up cost per patient is unchanged at a 5:1 cost ratio, so better ranking did not become a better follow-up policy. The bottom screenshot is the 'How accurate is it?' page of our web interface.");
  const nm = { base: "Base 207", "+history": "+ history", "+engineered": "+ ratios", "+hist+eng": "+ both" };
  const mn = { xgboost: "XGBoost", lightgbm: "LightGBM", catboost: "CatBoost", avg3: "Average of 3" };
  const chartCard = (x, title, labels, values, cols) => {
    card(s, x, TOP, 4.4, 3.4);
    txt(s, title, { x: x + 0.15, y: TOP + 0.08, w: 4.1, h: 0.3, fontFace: "Cambria", fontSize: 13, bold: true });
    s.addChart(pres.charts.BAR, [{ name: "Test ROC-AUC", labels, values }], lchart({ x: x + 0.05, y: TOP + 0.4, w: 4.3, h: 2.95, barDir: "col", chartColors: cols, showLegend: false, showValue: true, dataLabelFormatCode: "0.000", dataLabelFontSize: 11, dataLabelPosition: "outEnd",
      catAxisLabelFontSize: 10.5, valAxisMinVal: 0.66, valAxisMaxVal: 0.69, valAxisMajorUnit: 0.01, valAxisLabelFontSize: 9, valAxisLabelFormatCode: "0.00", valGridLine: { color: "E3E8EC", size: 0.5 } }));
  };
  chartCard(CX, "Feature sets (XGBoost, test AUC)", fs_.map(d => nm[d.name]), fs_.map(d => +d.test_auc.toFixed(4)), ["9AA5B1", TEAL, "9AA5B1", TEAL]);
  const mfo = ["xgboost", "lightgbm", "catboost", "avg3"].map(k => mf.find(d => d.name === k));
  chartCard(CX + 4.6, "Models with history features", mfo.map(d => mn[d.name]), mfo.map(d => +d.test_auc.toFixed(4)), ["9AA5B1", "9AA5B1", "9AA5B1", TEAL]);
  txt(s, "Axes zoomed to 0.66 to 0.69 to show small differences (0.5 = coin flip).", { x: CX, y: TOP + 3.43, w: CW, h: 0.25, fontSize: 10, italic: true, color: MUTC });
  const y2 = TOP + 3.8, h2 = BOT - y2;
  const p = pic(s, "sc_acc2", CX, y2 + 0.05, { w: 6.3, alt: "How accurate is it page" });
  const rx = CX + 6.3 + 0.25, rw = CX + CW - rx;
  callout(s, [{ text: "Result: ", options: { bold: true, color: TEAL } }, { text: `v3 reaches ${f3(V3.v3.roc_auc)} vs ${f3(V3.phase1.roc_auc)} (Phase I): ${sg(d1.auc)}, 95% CI ${f3(d1.auc_ci[0])} to ${f3(d1.auc_ci[1])}; vs v2 ${sg(d2.auc)}. PR-AUC ${sg(d1.pr)} (CI includes zero) and the cost per patient does not improve. Rejected: target encoding (leaked, AUC 0.56).` }], rx, y2, rw, p.h + 0.1, 11.5);
}

// ------------------------------------------------------------------ 7 Extension: imbalance strategies
{
  const x0 = get("XGB", "none"), xw = get("XGB", "class_weight"), xs = get("XGB", "SMOTE"), xt = get("XGB", "threshold");
  const ageHi = lvl("XGB", "class_weight", "age", "70+"), ageLo = lvl("XGB", "class_weight", "age", "<50");
  const s = content(7, SEC.rs, "Extension: imbalance strategies", "The threshold you deploy decides recall, not the algorithm: AUC stays 0.670 while recall goes 2% to 58%.",
    "[~1:30, RUN THE DEMO: python code/run_experiments.py, Experiment B, or open the Live evaluator and move the threshold slider] Hypotheses set before running: H1, class weighting and threshold tuning raise recall without changing ROC-AUC. H2, SMOTE gives no benefit over class weighting. H3, once a model flags patients, subgroup error rates diverge (next slide). Results: H1 supported: XGBoost recall goes from 1.7% to 58% with class weighting and 47% with a tuned threshold, ROC-AUC unchanged at 0.670; the price is precision, 18% to 20% of flags are real readmissions, and 27% to 36% of all patients are flagged. H2 supported: SMOTE leaves XGBoost at 1.4% and RF at 0%; only logistic regression responds (57%). Contribution beyond P1: P1 reports recall at the default threshold and no subgroup breakdown; we show recall is set by the operating point and that SMOTE is not a reliable fix for tree models.");
  const cats = ["LR", "RF", "XGB"], strats = ["none", "class_weight", "SMOTE", "threshold"], th = 4.0;
  card(s, CX, TOP, 4.7, th);
  txt(s, "Recall of readmitted patients, by strategy", { x: CX + 0.2, y: TOP + 0.1, w: 4.3, h: 0.3, fontFace: "Cambria", fontSize: 14, bold: true });
  s.addChart(pres.charts.BAR, strats.map(st => ({ name: st === "class_weight" ? "class weight" : st, labels: cats.map(c => c === "XGB" ? "XGBoost" : c), values: cats.map(m => +get(m, st).recall.toFixed(5)) })), lchart({
    x: CX + 0.05, y: TOP + 0.4, w: 4.6, h: th - 0.45, barDir: "col", barGrouping: "clustered", chartColors: ["9AA5B1", TEAL, CORAL, AMB], showLegend: true, legendPos: "b", legendFontSize: 10.5,
    showValue: true, dataLabelFormatCode: "0.00", dataLabelFontSize: 9, dataLabelPosition: "outEnd", catAxisLabelFontSize: 12, valAxisLabelFontSize: 10, valAxisMaxVal: 0.8, valAxisMinVal: 0, valAxisLabelFormatCode: "0.0" }));
  const rows = [["XGBoost", "AUC", "Recall", "Prec.", "Flagged"]];
  [["none", x0], ["class weight", xw], ["SMOTE", xs], ["threshold", xt]].forEach(([n, r]) => rows.push([n, f3(r.roc_auc), f2(r.recall), f2(r.precision), pct(r.flagged)]));
  table(s, rows, { x: CX + 4.9, y: TOP, w: 4.1, colW: [1.25, 0.7, 0.7, 0.7, 0.75], fs: 12, rowH: 0.4 });
  [["H1", "Weighting lifts recall " + pct(x0.recall) + " to " + pct(xw.recall) + "; AUC unchanged at " + f3(xw.roc_auc), TEAL, "✓"],
   ["H2", "SMOTE leaves XGBoost at " + pct(xs.recall) + " recall; only LR responds", TEAL, "✓"],
   ["H3", `Subgroup gaps appear once flagged (e.g. age: ${pct(ageHi.flag_rate)} of 70+ vs ${pct(ageLo.flag_rate)} of <50): next slide`, AMB, "~"]].forEach(([h, d, col, mark], i) => {
    const y = TOP + 2.2 + i * 0.6;
    card(s, CX + 4.9, y, 4.1, 0.54);
    s.addShape(pres.ShapeType.ellipse, { x: CX + 4.98, y: y + 0.1, w: 0.34, h: 0.34, fill: { color: col }, line: { color: col } });
    txt(s, mark, { x: CX + 4.98, y: y + 0.1, w: 0.34, h: 0.34, fontSize: 12, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
    txt(s, [{ text: h + "  ", options: { bold: true, color: col } }, { text: d }], { x: CX + 5.4, y, w: 3.55, h: 0.54, fontSize: 10.5, valign: "middle" });
  });
  const y2 = TOP + th + 0.2, h2 = BOT - y2;
  callout(s, [{ text: "What we learned beyond P1: ", options: { bold: true, color: TEAL } }, { text: `P1 stops at the default threshold, where every model catches at most 2% of readmissions. Moving the threshold or weighting classes catches ${pct(xt.recall)} to ${pct(xw.recall)}, at the price of flagging ${pct(xt.flagged)} to ${pct(xw.flagged)} of all patients with only about 1 in 5 flags correct. SMOTE is not a reliable fix for tree models.` }], CX, y2, CW, h2, 15.5);
}

// ------------------------------------------------------------------ 8 Extension: subgroup fairness
{
  const g = (m, st, grp, l) => lvl(m, st, grp, l);
  const ages = ["<50", "50-69", "70+"];
  const s = content(8, SEC.rs, "Extension: subgroup fairness", "Once patients are flagged, errors differ by group. Fairness must be checked at the deployed threshold.",
    "[~1:00] Hypothesis H3: once a model flags patients, error rates diverge across groups. Evidence on the held-out test set, XGBoost. Left chart: share of patients flagged by age group. With class weighting, 45% of patients aged 70+ are flagged against 27% of those under 50; with a tuned threshold 32% against 23%. Note the base readmission rate by age is similar (10.6% to 12.2%), so the gap comes from the model's inputs, such as more prior stays and medications, not from a very different readmission rate. Right chart: false-negative rate, the share of real readmissions missed, by gender and race group under class weighting: men are missed more than women (0.45 vs 0.39); African American and Caucasian patients are within 1 point for XGBoost (up to 6 points for logistic regression). Caveat: the 'none' and SMOTE settings look fair only because almost nobody is flagged, and the Other/Unknown race group has only 84 readmissions, too few to read. H3 is partly supported. The bottom screenshot is the Fairness page of our web interface.");
  card(s, CX, TOP, 4.4, 3.5);
  txt(s, "Share of patients flagged, by age", { x: CX + 0.15, y: TOP + 0.08, w: 4.1, h: 0.3, fontFace: "Cambria", fontSize: 13, bold: true });
  s.addChart(pres.charts.BAR, [{ name: "class weight", labels: ages, values: ages.map(a => +g("XGB", "class_weight", "age", a).flag_rate.toFixed(3)) }, { name: "tuned threshold", labels: ages, values: ages.map(a => +g("XGB", "threshold", "age", a).flag_rate.toFixed(3)) }], lchart({
    x: CX + 0.05, y: TOP + 0.4, w: 4.3, h: 3.05, barDir: "col", barGrouping: "clustered", chartColors: [TEAL, AMB], showLegend: true, legendPos: "b", legendFontSize: 10.5, showValue: true, dataLabelFormatCode: "0%", dataLabelFontSize: 11, dataLabelPosition: "outEnd",
    catAxisLabelFontSize: 11, valAxisMinVal: 0, valAxisMaxVal: 0.55, valAxisHidden: true, valGridLine: { style: "none" } }));
  const grpL = [["gender", "Female", "Female"], ["gender", "Male", "Male"], ["race", "AfricanAmerican", "African Am."], ["race", "Caucasian", "Caucasian"]];
  card(s, CX + 4.6, TOP, 4.4, 3.5);
  txt(s, "Real readmissions missed (FNR), class weight", { x: CX + 4.75, y: TOP + 0.08, w: 4.1, h: 0.3, fontFace: "Cambria", fontSize: 13, bold: true });
  s.addChart(pres.charts.BAR, [{ name: "FNR", labels: grpL.map(x => x[2]), values: grpL.map(([a, l]) => +g("XGB", "class_weight", a, l).FNR.toFixed(3)) }], lchart({
    x: CX + 4.65, y: TOP + 0.4, w: 4.3, h: 3.05, barDir: "col", chartColors: [SKY, CORAL, TEAL, AMB], showLegend: false, showValue: true, dataLabelFormatCode: "0.00", dataLabelFontSize: 11, dataLabelPosition: "outEnd",
    catAxisLabelFontSize: 10.5, valAxisMinVal: 0, valAxisMaxVal: 0.6, valAxisHidden: true, valGridLine: { style: "none" } }));
  const y2 = TOP + 3.7, h2 = BOT - y2;
  const p = pic(s, "sc_fair", CX, y2 + 0.05, { w: 5.7, alt: "Fairness page of the web interface" });
  const rx = CX + 5.7 + 0.25, rw = CX + CW - rx;
  callout(s, [{ text: "H3 partly supported. ", options: { bold: true, color: TEAL } }, { text: "Base readmission rates by age are similar (10.6% to 12.2%): the age gap comes from the model's inputs. Race gap for XGBoost is within 1 point. At threshold 0.5 everything looks fair only because nobody is flagged." }], rx, y2, rw, p.h + 0.1, 11.5);
}

// ------------------------------------------------------------------ 9 System demo
{
  const s = content(9, SEC.sy, "The working system", "Research demo on public data: not real patients, not a clinical tool.",
    "[~1:00, LIVE DEMO: run python code/web/server.py, open http://localhost:8501] Top row: the clinician worklist with alerts (57 high-risk patients, 36 with a previous 30-day return, 16 with three or more stays), the patient panel with plain-language reasons and suggested follow-up, and what the levels meant on held-out patients: about 23 in 100 High-risk patients came back, 12 Medium, 6 Low, against 11 overall. Bottom row: the 'Check one patient' page (custom patient with an explanation) and the 'How accurate is it?' page (Phase I vs v2 vs v3 and the adjustable cost explorer). Behind it is a validated scoring API with input checks, drift monitoring, an audit log that holds no patient data, 21 automated tests and a Docker setup. Be clear: this is a research demonstration on public 1999-2008 data, not a clinical tool; the suggested follow-up actions are generic examples and the attention-flag thresholds are our own rules, not validated clinical criteria.");
  const h1 = 3.65;
  const a = pic(s, "sc_alerts", CX, TOP + 0.05, { h: h1 });
  const dr = pic(s, "sc_drawer", CX + a.w + 0.2, TOP + 0.05, { h: h1 });
  const cx = CX + a.w + 0.2 + dr.w + 0.2, cwid = CX + CW - cx;
  card(s, cx - 0.05, TOP, cwid + 0.05, h1 + 0.1);
  txt(s, "Return rate by risk level", { x: cx + 0.08, y: TOP + 0.1, w: cwid - 0.12, h: 0.5, fontFace: "Cambria", fontSize: 12.5, bold: true });
  s.addChart(pres.charts.BAR, [{ name: "Returned within 30 days", labels: ["High", "Med", "Low"], values: ["High", "Medium", "Low"].map(k => +(DD.levels[k].rate * 100).toFixed(1)) }], lchart({
    x: cx - 0.05, y: TOP + 0.6, w: cwid + 0.05, h: 2.4, barDir: "col", chartColors: [CORAL, AMB, TEAL], showLegend: false, showValue: true, dataLabelFormatCode: '0"%"', dataLabelFontSize: 12, dataLabelPosition: "outEnd",
    catAxisLabelFontSize: 10.5, valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 30, valGridLine: { style: "none" } }));
  txt(s, `All patients: ${pct(DD.overall_rate)}`, { x: cx, y: TOP + 3.05, w: cwid - 0.1, h: 0.5, fontSize: 11, bold: true, color: SOFT, align: "center" });
  const y2 = TOP + h1 + 0.35, h2 = BOT - y2;
  const r = pic(s, "sc_risk", CX, y2 + 0.05, { h: h2 - 0.1 });
  pic(s, "sc_acc", CX + r.w + 0.25, y2 + 0.05, { h: h2 - 0.1 });
  txt(s, "Check one patient  ·  How accurate is it?", { x: CX, y: BOT + 0.03, w: CW, h: 0.25, fontSize: 10, italic: true, color: MUTC });
}

// ------------------------------------------------------------------ 10 Conclusion
{
  const s = content(10, SEC.cl, "Conclusion and Phase II", "Choose and report the operating point deliberately: AUC alone hides who gets flagged.",
    "[~0:45] Main findings: (1) P1's baseline reproduces within 0.013 AUC; (2) patient-level splitting removes a real leakage risk; (3) four models tie at ROC-AUC about 0.67; (4) recall depends on the operating point: class weighting or a tuned threshold lifts XGBoost recall from 2% to 47-58% at unchanged AUC, while SMOTE does not help trees; (5) flagging exposes subgroup differences, mainly by age; (6) patient history plus a three-model average adds +0.010 AUC, but the expected follow-up cost does not improve, so the ceiling is the data. We turned it into a clinician-facing demo with alerts, reasons and a validated API. Limitations: UCI data 1999 to 2008, no notes, no CMS-style label, fixed hyperparameters, one split, no clinical validation, no hospital integration. Phase II: apply for MIMIC-IV access and add notes plus structured late fusion with an operationally defined label and only features known at prediction time, using a reduced set of models; add temporal validation; agree the cost ratio and follow-up actions with clinicians; silent trial before any pilot.");
  const cw = 2.85, gap = 0.225, y = TOP, h = 3.75;
  const g = V3.delta_vs_phase1;
  [["Findings", TEAL, [`Baseline reproduced: ${f3(A.repro.XGB.encounter_split.roc_auc)} vs 0.667`, "Four models tie at AUC about 0.67", `Recall ${pct(get("XGB", "none").recall)} → ${pct(get("XGB", "threshold").recall)}–${pct(get("XGB", "class_weight").recall)} with weighting or threshold`, `Model v3: AUC ${f3(V3.v3.roc_auc)} (${sg(g.auc)}), small real gain`]],
   ["Limitations", CORAL, ["1999–2008 data, no clinical notes", "No CMS-style label or text fusion (needs MIMIC-IV)", "One split and seed", "No clinical validation or hospital integration"]],
   ["Built so far", AMB, ["Reproduction and comparison code", "Scoring API with input checks and drift monitor", "Clinician worklist web demo", "21 automated tests"]]].forEach(([t, col, items], i) => {
    const x = CX + i * (cw + gap);
    card(s, x, y, cw, h);
    s.addShape(pres.ShapeType.ellipse, { x: x + 0.22, y: y + 0.26, w: 0.24, h: 0.24, fill: { color: col }, line: { color: col } });
    txt(s, t, { x: x + 0.6, y: y + 0.18, w: cw - 0.72, h: 0.4, fontFace: "Cambria", fontSize: 17, bold: true, color: col, valign: "middle" });
    txt(s, bullets(items), { x: x + 0.22, y: y + 0.8, w: cw - 0.4, h: h - 0.9, fontSize: 13, paraSpaceAfter: 7 });
  });
  const ry = y + h + 0.25, rh = BOT - ry;
  txt(s, "PHASE II ROADMAP (planned, not yet done): each step follows from a Phase I finding", { x: CX, y: ry, w: CW, h: 0.3, fontSize: 11.5, bold: true, color: TEAL, charSpacing: 1 });
  const road = [["1  Get the data", "Apply for MIMIC-IV with notes", "Ceiling is the data (AUC ≈ 0.68)"], ["2  Define the label", "Operational readmission definition; discharge-time features only", "Instructor feedback; leakage matters"],
    ["3  Add text", "Notes + structured late fusion, few models, compare with v3", "P2 and P5 say text helps, P3 says no"], ["4  Validate", "Later time period, subgroup audit, cost ratio with clinicians, silent trial", "Threshold decides who is flagged"]];
  const rw = (CW - 0.6) / 4;
  road.forEach(([t, d, why], i) => {
    const x = CX + i * (rw + 0.2);
    card(s, x, ry + 0.38, rw, rh - 0.38, i === 0 ? TINT : CARD, i === 0 ? "9CCFD6" : LINE);
    txt(s, t, { x: x + 0.12, y: ry + 0.46, w: rw - 0.24, h: 0.3, fontFace: "Cambria", fontSize: 12.5, bold: true });
    txt(s, d, { x: x + 0.12, y: ry + 0.8, w: rw - 0.24, h: 0.8, fontSize: 10.5, color: SOFT });
    txt(s, "Because: " + why, { x: x + 0.12, y: ry + 1.58, w: rw - 0.24, h: rh - 1.62, fontSize: 9.5, italic: true, color: MUTC });
    if (i < 3) s.addShape(pres.ShapeType.line, { x: x + rw + 0.01, y: ry + 0.38 + (rh - 0.38) / 2, w: 0.18, h: 0, line: { color: MUTC, width: 1.5, endArrowType: "triangle" } });
  });
}

(async () => {
  const out = path.join(ROOT, process.env.DECK_NAME || "Phase_I_Final_Presentation.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();

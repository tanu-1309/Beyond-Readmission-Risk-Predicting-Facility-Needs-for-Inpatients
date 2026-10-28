"""Builds the Phase II AI System Technical Report (Word) from the saved results. Run: python code/build_report.py"""
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
J = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
R, C, E, NY = (J(f"results/postacute/{n}.json") for n in ("postacute_results", "compare", "system_eval", "ny_results"))
f = lambda x: f"{x:.3f}"
pc = lambda x: f"{100 * x:.0f}%"
NAVY = RGBColor(0x0E, 0x29, 0x41)
WIDTH = 7.1


# ---------------------------------------------------------------- the worked percentage, computed from the saved model
def worked_example():
    sys.path[:0] = [str(ROOT / "code"), str(ROOT / "code/postacute")]
    import numpy as np
    import app as A
    v = dict(age_num=85, number_inpatient=1, number_emergency=0, number_outpatient=0, prior_enc=1, prior_los_mean=6,
             admission_type="Emergency", admission_source="Emergency room", payer="MC", spec="InternalMedicine",
             diag="Injury", gender="Female", race="Caucasian")
    X = A.typed_row(v)
    sv = A.EXPL.shap_values(X[A.COLS].values)[0]
    start = float(np.ravel(A.EXPL.expected_value)[0])
    named = [float(sv[A.COLS.index(c)]) for c in ("age_num", "diag_Injury", "payer_MC", "prior_los_mean")]
    total = start + float(sv.sum())
    raw = float(A.MODEL.predict_proba(X[A.COLS].values)[0, 1])
    assert abs(1 / (1 + math.exp(-total)) - raw) < 1e-4
    return start, named, float(sv.sum()) - sum(named), total, raw, float(A.risk(X)[0])


# ---------------------------------------------------------------- architecture figure
def architecture():
    fig, ax = plt.subplots(figsize=(10, 4.9), dpi=200)
    ax.set_xlim(0, 100); ax.set_ylim(0, 51); ax.axis("off")

    def box(x, y, w, h, title, text, fill):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2", fc=fill, ec="#0E2941", lw=1))
        ax.text(x + w / 2, y + h - 1.9, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color="#0E2941")
        ax.text(x + w / 2, y + (h - 3.2) / 2, text, ha="center", va="center", fontsize=8, color="#222222", linespacing=1.4)

    def arrow(a, b, label="", dx=0, dy=1.2, style="->"):
        ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle=style, color="#0E2941", lw=1.3))
        if label:
            ax.text((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy, label, ha="center", va="center", fontsize=7.8, color="#444444")

    ax.text(0, 49.8, "A. TRAINING (done once, offline)", fontsize=9, fontweight="bold", color="#6A4FB3")
    blue, lav, green = "#E8F0FA", "#EEE8FB", "#E6F4EC"
    box(1, 37.5, 17, 10, "Hospital records", "UCI data\n101,766 visits", blue)
    box(22, 37.5, 19, 10, "features.py", "admission-day facts\n76 numbers per visit", blue)
    box(45, 37.5, 26, 10, "run_postacute.py", "split by patient, train 3 models,\nchoose XGBoost, calibrate, test", blue)
    box(76, 37.5, 23, 10, "Saved model", "postacute_model.joblib\nXGBoost + calibrator", lav)
    for a, b in ((18.4, 21.6), (41.4, 44.6), (71.4, 75.6)):
        arrow((a, 42.5), (b, 42.5))

    ax.text(0, 30.6, "B. USE (every time staff use the website)", fontsize=9, fontweight="bold", color="#6A4FB3")
    box(1, 13, 23, 15, "Web browser", "index.html, ui.css\nauth.js: sign-in, sync\napp.js: predict, worklist, results\ncare.js: early steps, bookings", green)
    box(41, 13, 24, 15, "Flask server: app.py", "check the input\nbuild the 76 numbers\nXGBoost, then calibrator\nSHAP reasons, ranking", lav)
    box(77, 13, 22, 15, "accounts.py", "sign-in, roles, CSRF\nplans, bookings,\nsaved patients,\nactivity log", lav)
    box(77, 0.5, 22, 7.5, "SQLite: desk.db", "shared by all staff", blue)
    arrow((24.6, 23), (40.4, 23), "details (JSON)")
    arrow((40.4, 18), (24.6, 18), "%, reasons, rank", dy=-1.5)
    arrow((65.6, 20.5), (76.4, 20.5), "saves", style="<->")
    arrow((88, 12.6), (88, 8.4), style="<->")
    arrow((87.5, 37.1), (58, 28.6))
    ax.text(52, 32.8, "loaded once at start-up", fontsize=7.8, color="#444444", ha="right")
    out = ROOT / "results/render_pa"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "report_architecture.png", bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    return out / "report_architecture.png"


# ---------------------------------------------------------------- document helpers
doc = Document()
s = doc.sections[0]
s.page_width, s.page_height = Inches(8.5), Inches(11)
s.left_margin = s.right_margin = Inches(0.7)
s.top_margin = s.bottom_margin = Inches(0.55)
s.footer_distance = Inches(0.3)
st = doc.styles["Normal"]
st.font.name, st.font.size = "Calibri", Pt(10)
st.paragraph_format.space_after, st.paragraph_format.line_spacing = Pt(3), 1.0
for name, size in (("Title", 15), ("Heading 1", 12), ("Heading 2", 10.5)):
    h = doc.styles[name]
    h.font.name, h.font.size, h.font.color.rgb = "Calibri", Pt(size), NAVY
    fonts = h.element.get_or_add_rPr().get_or_add_rFonts()
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        fonts.attrib.pop(qn(a), None)
    h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(7), Pt(3)
    h.paragraph_format.keep_with_next = True
doc.styles["List Bullet"].font.size = Pt(10)

foot = s.footer.paragraphs[0]
foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
field = OxmlElement("w:fldSimple")
field.set(qn("w:instr"), "PAGE")
foot._p.append(field)


def para(text, italic=False, size=None, keep=False):
    p = doc.add_paragraph()
    for i, part in enumerate(text.split("**")):
        r = p.add_run(part)
        r.bold, r.italic = bool(i % 2), italic
        if size:
            r.font.size = Pt(size)
    p.paragraph_format.keep_with_next = keep
    return p


def bullets(items):
    for text in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(1)
        for i, part in enumerate(text.split("**")):
            p.add_run(part).bold = bool(i % 2)


def shade(cell, colour):
    x = OxmlElement("w:shd")
    x.set(qn("w:val"), "clear"); x.set(qn("w:fill"), colour)
    cell._tc.get_or_add_tcPr().append(x)


def table(head, rows, widths, size=8.5, caption=None, first_bold=False):
    if caption:
        p = para(caption, italic=True, size=8.5, keep=True)
        p.paragraph_format.space_after = Pt(2)
    t = doc.add_table(rows=1, cols=len(head))
    t.style, t.alignment, t.autofit = "Table Grid", WD_TABLE_ALIGNMENT.CENTER, False
    for row in rows:
        t.add_row()
    for n, (row, values) in enumerate(zip(t.rows, [head] + rows)):
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for k, (cell, v, w) in enumerate(zip(row.cells, values, widths)):
            cell.width = Inches(w)
            cell.text = str(v)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.keep_with_next = n < len(rows) and len(rows) < 12
            for r in p.runs:
                r.font.size = Pt(size)
                r.bold = n == 0 or (first_bold and k == 0)
            if n == 0:
                shade(cell, "D9D2F0")
    t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    gap = doc.add_paragraph()
    gap.paragraph_format.space_after, gap.paragraph_format.line_spacing = Pt(0), 0.6


# ---------------------------------------------------------------- content
start, named, rest, total, raw, cal = worked_example()
final, caught, aged = R["final"]["calibrated"], C["model"]["caught"], C["age"]["caught"]
g = {x["group"]: x for x in R["subgroups"]}
h = {x["group"]: x for x in NY["subgroups"]}
ci, t, res = R["final"]["auc_ci"], NY["transfer"], E["resources"]

doc.add_heading("Beyond Readmission Risk: Predicting Facility Needs for Inpatients", 0)
para("Phase II AI System Technical Report. Group 3, Topics in Applied AI: Gavinnolla Tanusree Reddy, Venu Gopal Reddy Jakku, Mohammad Riyaz, Rohith Nelluri, Arya Rajeshkumar Chauhan", italic=True, size=9)
para(f"**In short:** on the day a patient is admitted, our web system estimates the chance that they will need after care in a facility (nursing facility, rehabilitation or another hospital) instead of going home. It shows the main reasons, ranks patients and helps the care team start planning. On {E['n_test']:,} unseen admissions it ranks patients with ROC-AUC {f(final['roc_auc'])}, against {f(C['age_auc'])} for age alone. It supports staff and does not decide.")

doc.add_heading("1. System objective and connection to Phase I", 1)
para("**Problem.** Arranging after care takes days. When planning starts late, a patient who is medically ready can wait in a hospital bed, and teams cannot assess every patient closely on the first day.")
para("**Objectives.** (1) Estimate the need for a facility using only admission-day information. (2) Explain each estimate. (3) Rank patients to fit the team's capacity. (4) Turn the result into tracked early steps.")
para("**Phase I** studied 30-day readmission after Emi-Johnson and Nkrumah [1]. Our rebuild reached ROC-AUC 0.680 for XGBoost against the published 0.667. Its findings shaped Phase II:", keep=True)
table(["Phase I finding", "Phase II design decision"], [
    ["Readmission is hard to predict and a warning gives no clear action", "Predict need for a facility, which staff can start arranging"],
    ["Inputs described the whole stay, so the answer came late", "Use only information available at admission"],
    ["89% accuracy while flagging only 0.3% of patients", "Judge by patients found at a fixed workload, against simple rules"],
    ["6,798 patients appeared in both training and test data", "Split by patient (70/15/15), enforced by a test"],
    ["SMOTE did not help; groups differed [2]", "Test imbalance methods again and report subgroup results"],
    ["Data from 1999 to 2008", "Add a later-year check on New York records, 2021 to 2023"]], [3.55, 3.55])

doc.add_heading("1.1 The published study, our main data and the New York check", 2)
table(["Item", "Published study [1] (Phase I baseline)", "Main data: UCI (runs our system)", "Second check: New York"], [
    ["Source and years", "UCI Diabetes, 130 US hospitals, 1999-2008", "Same UCI dataset", "New York SPARCS public discharges, 2021-2023"],
    ["Records", "101,766 encounters", "101,766 read; 93,922 used (66,941 patients)", "124,977 downloaded; 110,461 used"],
    ["Who", "Adults with diabetes; deaths and hospice removed", "Only visits ending at home or a facility", "Adults, diabetes as main diagnosis; home or facility"],
    ["Question", "Readmitted within 30 days? (about 11% yes)", "Facility instead of home? (22% yes)", "Same question as main (18-19% yes)"],
    ["Time of prediction", "Not stated; inputs include length of stay and medicines", "At admission", "At arrival"],
    ["Inputs", "Demographics, admission and discharge, lab, medicine, past stays; count not stated", "76 columns: patient, arrival, diagnosis group, specialty, insurance, history", "8 fields: age group, gender, race, ethnicity, admission type, emergency flag, payment, region"],
    ["Patient history", "Prior hospitalisations", "Same patient's earlier stays only", "None (no patient ID)"],
    ["Missing values", "Mean imputation", "\"Unknown\" group; -1 for no history", "\"Unknown\" group"],
    ["Split", "80/20 stratified; by patient not stated", "By patient: 65,673 train, 14,200 validation, 14,049 test", "By year: 2021 train (36,171), 2022 calibrate (36,615), 2023 test (37,675)"],
    ["Imbalance", "Class weighting; SMOTE not applied", "None kept (weights and SMOTE tested)", "None"],
    ["Models", "Logistic regression, random forest, XGBoost, deep network", "Logistic regression, random forest, XGBoost", "Same three"],
    ["Calibration", "Not stated", "Isotonic", "Isotonic"],
    ["Explanation", "SHAP, overall", "SHAP, for each patient", "None on screen"],
    ["Fairness check", "Not reported", "Age, gender, race", "Age, gender, race, ethnicity"],
    ["XGBoost ROC-AUC", "0.667", f"{f(final['roc_auc'])} (age alone {f(C['age_auc'])})", f"{f(NY['final']['roc_auc'])} (age alone {f(NY['age_auc'])})"],
    ["Working application", "None described", "Full web system", "Shown on the Results page (not used on Predict)"]],
    [1.05, 1.85, 2.1, 2.1], size=8, first_bold=True,
    caption="The study's 0.667 answers a different question (readmission), so it must not be compared directly with our 0.777 or 0.724.")

doc.add_heading("2. System design and architecture", 1)
doc.add_picture(str(architecture()), width=Inches(5.9))
doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.paragraphs[-1].paragraph_format.keep_with_next = True
para("Figure 1. Training happens once. The website only loads the saved model and applies it; it does not learn while being used.", italic=True, size=8.5)

doc.add_heading("2.1 How the web page is connected to the model", 2)
para("The pages are plain HTML and JavaScript. They never run the model. They send data with fetch() to web addresses on the Flask server and draw the JSON that comes back.", keep=True)
table(["What the user does", "Browser code", "Server address", "What the server does"], [
    ["Opens the site, signs in", "auth.js", "/api/me, /api/login", "Checks the password hash and starts a session"],
    ["Opens Predict", "app.js loadPredict", "/api/schema", "Sends the fields and choices to build the form"],
    ["Moves a slider or picks a value", "app.js estimate, show", "/api/predict", "Builds 76 numbers, scores, returns %, reasons"],
    ["Types a patient number", "app.js findPatient", "/api/patient/<number>", "Looks up the record and scores it"],
    ["Save to worklist", "app.js saveToList", "/api/saved", "Validates and stores; typed patients get 900000000+"],
    ["Opens Home or Worklist", "care.js ensureBoard", "/api/sample, /api/board", "Loads and ranks a 300-patient demo list"],
    ["Uploads a CSV list", "app.js score", "/api/board", "Checks columns and rows (max 2,000), scores, ranks"],
    ["Arranges or confirms a step", "care.js, app.js", "/api/appts, /api/plan", "Stores the demo booking and step status"],
    ["Keeps screens in step", "auth.js sync (8 s)", "/api/state", "Returns shared plans, bookings, saved patients"]],
    [1.75, 1.4, 1.35, 2.6])
para("Apart from sign-in and first setup, every address under /api needs a signed-in user, and every change also needs a CSRF token that auth.js adds automatically.")

doc.add_heading("2.2 How the percentage is produced", 2)
para("**Training** built 300 small decision trees (at most four questions deep), each correcting the errors of the ones before. Each tree ends in a small positive or negative number. **Prediction** adds them up, turns the total into a probability and calibrates it. Real example from the site (\"Older, emergency\": age 85, injury, Medicare, one earlier stay of 6 days):", keep=True)
table(["Step", "Calculation", "Value"], [
    ["1. Form to numbers", "age_num = 85, diag_Injury = 1, payer_MC = 1, ... other choices 0", "76 numbers"],
    ["2. Starting score", "The model's baseline before looking at this patient (log-odds)", f"{start:+.3f}"],
    ["3. Effect of each fact", f"Age {named[0]:+.3f}; injury {named[1]:+.3f}; Medicare {named[2]:+.3f}; earlier stay length {named[3]:+.3f}; other 72 columns {rest:+.3f}", f"total {total:+.3f}"],
    ["4. To a probability", f"1 / (1 + e^-({total:.3f}))", f"{raw:.3f}"],
    ["5. Calibration", "Isotonic curve learned on the 14,200 validation patients", f"{cal:.3f}, shown as {pc(cal)}"],
    ["6. Label and next step", f"Fixed rule: at least twice the average ({pc(2 * R['prevalence']['test'])}) is High; at least the average ({pc(R['prevalence']['test'])}) is Above average", "High chance"]],
    [1.45, 4.35, 1.3])
para("The step 3 amounts are SHAP values: they show how much each fact moved this score, and the largest appear under **Why**. They are not percentage points and do not prove cause. Steps 1 to 5 are the learned model; step 6 and the suggested appointments are ordinary rules.")

doc.add_heading("3. Implementation", 1)
table(["Model or method", "Settings and role"], [
    ["XGBoost (chosen)", "300 trees, depth 4, learning rate 0.05, 80% of rows and columns per tree, fixed seed 42; no grid search"],
    ["Random forest", "300 trees, at least 10 patients per leaf; comparison model"],
    ["Logistic regression", "Standardised inputs; simple comparison model"],
    ["Isotonic regression", "Calibrates XGBoost on validation patients, never on test patients"],
    ["SHAP TreeExplainer", "Per-patient reasons and overall feature importance"]], [1.6, 5.5])
table(["Technology", "Used for"], [
    ["Python 3.12, pandas 3.0, NumPy", "Data preparation and the server"],
    ["scikit-learn 1.8, XGBoost 3.4, SHAP 0.54, imbalanced-learn", "Models, calibration, metrics, explanations, SMOTE test"],
    ["Flask 3.1 (waitress for production), SQLite, Werkzeug", "Web server, shared storage, password hashing"],
    ["HTML, CSS, JavaScript, Chart.js", "Pages and charts"],
    ["pytest, Docker file", "Automated tests (46) and optional container"]], [3.2, 3.9])
para("**Important design decisions**", keep=True)
bullets([
    "**No future information.** Lab and procedure counts, medicines, length of stay, discharge fields and readmission are excluded. A test fails if one enters the features.",
    "**History is strictly earlier.** It comes only from the same patient's previous visits.",
    "**Trees for table data.** Gradient boosting [3] handles combinations of facts and works with fast SHAP explanations [4].",
    "**Same code for training and use** (features.py), so columns match; missing columns are filled with 0.",
    "**Our own AI work** is the feature design, training, comparison, calibration, evaluation and audit. The system calls no external AI service."])

doc.add_heading("4. Evaluation and results", 1)
para(f"**Setup.** Main test set: {E['n_test']:,} admissions from patients not used in training, 22% facility. The calibration and cut-off were fitted on validation patients. **Metrics:** ROC-AUC (chance a facility patient is ranked above a home patient; 0.5 is guessing); PR-AUC (quality of the flagged list; chance level 0.22); Brier score (error of the percentages; lower is better); found per 100 (facility patients reached when the team takes the top 10% or 30%).")
table(["Method", "ROC-AUC", "PR-AUC", "Brier", "Found/100 at 10%", "Found/100 at 30%"], [
    ["XGBoost, calibrated (final)", f(final["roc_auc"]), f(final["pr_auc"]), f(final["brier"]), round(100 * caught[9]), round(100 * caught[29])],
    ["Random forest", f(R["models"]["RF"]["tuned"]["roc_auc"]), f(R["models"]["RF"]["tuned"]["pr_auc"]), f(R["models"]["RF"]["tuned"]["brier"]), "-", "-"],
    ["Logistic regression", f(R["models"]["LR"]["tuned"]["roc_auc"]), f(R["models"]["LR"]["tuned"]["pr_auc"]), f(R["models"]["LR"]["tuned"]["brier"]), "-", "-"],
    ["Baseline: age alone", f(C["age_auc"]), "-", "-", round(100 * aged[9]), round(100 * aged[29])],
    ["Baseline: random choice", "0.500", "0.221", "-", 10, 30]], [2.3, 0.85, 0.85, 0.75, 1.15, 1.2])
para(f"The 95% confidence interval for the final ROC-AUC is {f(ci[0])} to {f(ci[1])}. At the cut-off ({pc(E['threshold'])}) it flags {pc(final['flagged'])} of patients, with recall {pc(final['recall'])} and precision {pc(final['precision'])}. Flagging as many patients as the rule \"age 75 or older\" (45%), it finds 78 of 100 and the rule finds 70. The gain is consistent but modest, and the three models are close.")
table(["What was changed (same test set)", "ROC-AUC", "Brier"],
      [[f"Information added in turn: {k.lstrip('+ ')}", f(v["roc_auc"]), f(v["brier"])] for k, v in list(R["ablation"].items())[:3]]
      + [["Imbalance: class weights", f(R["imbalance"]["class_weight"]["at_0_5"]["roc_auc"]), f(R["imbalance"]["class_weight"]["at_0_5"]["brier"])],
         ["Imbalance: SMOTE (artificial examples)", f(R["imbalance"]["SMOTE"]["at_0_5"]["roc_auc"]), f(R["imbalance"]["SMOTE"]["at_0_5"]["brier"])],
         ["Without calibration", f(R["final"]["raw"]["roc_auc"]), f(R["final"]["raw"]["brier"])],
         ["Retrained without race", f(E["ablation"][2]["roc_auc"]), f(E["ablation"][2]["brier"])]]
      + [[f"Missing at admission: {x['condition']}", f(x["roc_auc"]), "-"] for x in E["robustness"][1:]], [5.1, 1.0, 1.0],
      caption="Component and robustness tests")
para("Diagnosis and specialty add the most. The recorded diagnosis is coded for the whole stay, so the full result is optimistic for the first hours. Calibration changes nothing measurable here and is kept as a safeguard.")

doc.add_heading("4.1 New York later-year check", 2)
w = NY["workload"][0]
para(f"A separate simpler model was trained on 2021, calibrated on 2022 and tested on {NY['n']['test_2023']:,} admissions from 2023. ROC-AUC is {f(NY['final']['roc_auc'])} (95% interval {f(NY['final']['auc_ci'][0])} to {f(NY['final']['auc_ci'][1])}) against {f(NY['age_auc'])} for age; at a 10% workload it finds {100 * w['model']:.0f} per 100 against {100 * w['age']:.0f}. A model trained on 1999-2008 data with nine shared fields reached {f(t['old_1999_2008']['roc_auc'])} on 2023 patients but predicted {pc(t['old_mean_predicted'])} on average when {pc(t['actual_rate'])} happened, so old models need recalibration.")

doc.add_heading("4.2 Successful and unsuccessful cases", 2)
KIND = {"found (true positive)": "Correctly flagged", "missed (false negative)": "Missed", "false alarm (false positive)": "False alarm", "correctly left (true negative)": "Correctly not flagged"}
table(["Result", "Age", "Chance", "Main reasons"], [[KIND[c["kind"]], c["age"], pc(c["risk"]), "; ".join(x["text"] for x in c["reasons"][:2])] for c in E["cases"]],
      [1.5, 0.7, 0.6, 4.3], caption=f"One middle-scored patient of each kind; cut-off {pc(E['threshold'])}")
m, tp, fp = (E["errors"][k] for k in ("missed (false negative)", "found (true positive)", "false alarm (false positive)"))
para(f"**Why it fails.** {m['n']:,} facility patients were missed. Their mean age is {m['mean_age']:.0f} and {pc(m['share_under_70'])} are under 70, against {pc(tp['share_under_70'])} of those found: age dominates, so a younger patient with a serious reason (the injury above) stays below the cut-off. The {fp['n']:,} false alarms look like the correct ones (mean age {fp['mean_age']:.0f}); the records say nothing about mobility or family help, which would separate them.")

doc.add_heading("5. Limitations and responsible AI", 1)
table(["Group (main test set)", "Recall", "Group (New York 2023)", "Recall"], [
    ["Age under 50 / 70 and over", f"{pc(g['<50']['recall'])} / {pc(g['70+']['recall'])}", "Age 30-49 / 70 and over", f"{pc(h['30 to 49']['recall'])} / {pc(h['70 or Older']['recall'])}"],
    ["Men / women", f"{pc(g['Male']['recall'])} / {pc(g['Female']['recall'])}", "Men / women", f"{pc(h['M']['recall'])} / {pc(h['F']['recall'])}"],
    ["African American / Caucasian", f"{pc(g['AfricanAmerican']['recall'])} / {pc(g['Caucasian']['recall'])}", "Black / White", f"{pc(h['Black/African American']['recall'])} / {pc(h['White']['recall'])}"],
    ["", "", "Hispanic / non-Hispanic", f"{pc(h['Spanish/Hispanic']['recall'])} / {pc(h['Not Span/Hispanic']['recall'])}"]],
    [2.2, 1.0, 2.6, 1.3], caption="Recall: share of patients who needed a facility that the model flagged")
bullets([
    "**Fairness:** the gaps above are reported, not fixed. Removing race does not lower ROC-AUC, but we did not test whether it narrows gaps.",
    "**Data:** main data is from 1999-2008 and covers patients with diabetes. The label is where patients went, which also reflects insurance, beds and family, not only medical need.",
    "**Privacy:** public de-identified data. Uploaded lists are not stored. Saved typed patients keep form values and a number, no name. Do not enter real patient data.",
    "**Security:** hashed passwords, staff and admin roles, CSRF tokens, lockout after 5 wrong tries, 30-minute sessions, local-only by default. The database is not encrypted, there is no outside audit, network sharing uses a self-signed certificate and the container option has no HTTPS.",
    "**Reliability:** 46 automated tests cover features, splits, sign-in and the server addresses. There is no monitoring for data drift.",
    "**Explainability and hallucination:** SHAP describes the model, not medical cause. No generative model is used, so no text is invented, but estimates can be wrong.",
    "**Safety:** a score must never be used to refuse care, limit options or decide discharge. Staff decide. Appointments are a demonstration and contact nobody.",
    "**Not yet shown:** that it shortens waiting or helps real planners."])

doc.add_heading("6. Computational and resource considerations", 1)
table(["Item", "Measured value"], [
    ["Hardware", f"{res['machine']} (ordinary computer)"],
    ["Training time", "; ".join(f"{n} {c['train_seconds']:.1f} s" for n, c in E["cost"].items())],
    ["One prediction with reasons", f"{res['one_patient_ms_median']} ms median, {res['one_patient_ms_p95']} ms at the 95th percentile"],
    ["300 patients at once", f"{res['batch_300_seconds']} s"],
    ["Model file / API cost", f"{res['model_file_mb']} MB / zero"]], [2.0, 5.1])
para("**Scalability limits:** a single development server, a single SQLite file, data held in memory and uploads capped at 2 MB and 2,000 rows. Hospital use would need a production server, a managed database, a link to the record system, monitoring and local revalidation. **Next steps:** recent data from all patients, updates during the stay, fairness improvements and testing with discharge planners.")

para("**References**", keep=True)
for ref in [
    "[1] Emi-Johnson and Nkrumah (2025). Predicting 30-Day Hospital Readmission in Patients With Diabetes Using Machine Learning on Electronic Health Record Data. Cureus 17(4): e82437. doi:10.7759/cureus.82437",
    "[2] Al-Zanbouri, Sharma and Raza (2024). Equity in Healthcare: Analyzing Disparities in Machine Learning Predictions of Diabetic Patient Readmissions. arXiv:2403.19057",
    "[3] Chen and Guestrin (2016). XGBoost: A Scalable Tree Boosting System. KDD 2016.",
    "[4] Lundberg and Lee (2017). A Unified Approach to Interpreting Model Predictions. NeurIPS 2017."]:
    para(ref, size=8.5).paragraph_format.space_after = Pt(0)
para("AI assistance disclosure: the code, analyses, slides and this report were developed with an AI assistant (Claude). The team is responsible for checking and explaining the work.", italic=True, size=8.5)

doc.save(ROOT / "Phase_II_Technical_Report.docx")
print("saved")

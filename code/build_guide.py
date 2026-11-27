"""Team preparation guide (PDF). Run from anywhere: python code/build_guide.py"""
from pathlib import Path

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import CondPageBreak, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = Path(__file__).resolve().parent.parent / "Group3_Preparation_Guide.pdf"
INK, LAV, PALE = colors.HexColor("#2b2b2b"), colors.HexColor("#5b46b8"), colors.HexColor("#eee9fd")
WIDTH = A4[0] - 32 * mm

base = getSampleStyleSheet()["Normal"]
P = ParagraphStyle("p", parent=base, fontName="Helvetica", fontSize=10, leading=13.5, textColor=INK, spaceAfter=5)
CELL = ParagraphStyle("c", parent=P, fontSize=9, leading=12, spaceAfter=0)
HEAD = ParagraphStyle("h", parent=CELL, fontName="Helvetica-Bold")
TITLE = ParagraphStyle("t", parent=P, fontName="Helvetica-Bold", fontSize=24, leading=29, textColor=LAV)
H1 = ParagraphStyle("h1", parent=P, fontName="Helvetica-Bold", fontSize=15, leading=20, textColor=LAV, spaceBefore=12, spaceAfter=8)
H2 = ParagraphStyle("h2", parent=P, fontName="Helvetica-Bold", fontSize=11.5, leading=16, spaceBefore=5, spaceAfter=3)
BUL = ParagraphStyle("b", parent=P, leftIndent=12, bulletIndent=2, spaceAfter=3)

story = []
p = lambda t: story.append(Paragraph(t, P))
h2 = lambda t: story.append(Paragraph(t, H2))
bl = lambda *items: story.extend(Paragraph(t, BUL, bulletText="•") for t in items)


def h1(t, new_page=False):
    story.append(PageBreak() if new_page else CondPageBreak(60 * mm))
    story.append(Paragraph(t, H1))


def table(rows, widths):
    data = [[Paragraph(str(c), HEAD if i == 0 else CELL) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[WIDTH * w for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), PALE), ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cfc5f2")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story.extend([t, Spacer(1, 5)])


def diagram():
    d = Drawing(WIDTH, 150)

    def box(x, y, w, title, sub):
        d.add(Rect(x, y, w, 44, rx=6, ry=6, fillColor=PALE, strokeColor=LAV))
        d.add(String(x + w / 2, y + 26, title, textAnchor="middle", fontName="Helvetica-Bold", fontSize=9, fillColor=INK))
        d.add(String(x + w / 2, y + 12, sub, textAnchor="middle", fontName="Helvetica", fontSize=7.5, fillColor=INK))

    def arrow(x1, y1, x2, y2):
        d.add(Line(x1, y1, x2, y2, strokeColor=INK))
        if y1 == y2:
            s = 1 if x2 > x1 else -1
            d.add(Polygon([x2, y2, x2 - 6 * s, y2 + 3, x2 - 6 * s, y2 - 3], fillColor=INK))
        else:
            d.add(Polygon([x2, y2, x2 - 3, y2 - 6, x2 + 3, y2 - 6], fillColor=INK))

    w, gap = 105, (WIDTH - 4 * 105) / 3
    xs = [i * (w + gap) for i in range(4)]
    for x, (a, b) in zip(xs, [("Staff", "uses a browser"), ("Web pages", "HTML, CSS, JavaScript"), ("Flask server", "checks and prepares"), ("Model + SHAP", "chance and reasons")]):
        box(x, 95, w, a, b)
    for i in range(3):
        arrow(xs[i] + w, 123, xs[i + 1], 123)
        arrow(xs[i + 1], 111, xs[i] + w, 111)
    box(xs[2], 10, w, "SQLite database", "accounts, plans, bookings")
    arrow(xs[2] + w / 2, 54, xs[2] + w / 2, 95)
    box(xs[3], 10, w, "Saved model file", "trained once")
    arrow(xs[3] + w / 2, 54, xs[3] + w / 2, 95)
    story.extend([d, Spacer(1, 6)])


# ---------------------------------------------------------------- cover and team plan
story.append(Paragraph("Project Preparation Guide", TITLE))
p("<b>Who will need a nursing facility?</b> Group 3, Topics in Applied AI, Phase II")
p("Read sections 1 to 6 together. Then study your own part in section 8. Everyone must be able to explain the whole project.")

h1("1. Who does what")
table([["Member", "Project role", "Hands-on task", "Report section to check", "Test or check", "Presents"],
       ["Venu", "Research and documentation", "Train on 25%, 50% and 100% of the training data and compare", "Objective and link to Phase I", "Re-run the Phase I results", "Slides 1-4"],
       ["Arya", "AI model and system architecture", "Re-train and compare the three methods", "Design and architecture", "Check numbers match the report", "Slides 9-12"],
       ["Tanusree", "Website and integration", "Fix one website issue and update the demo guide", "Implementation and technologies", "Run the demo on another browser or laptop", "Slides 5-8"],
       ["Riyaz", "Evaluation", "Chart the results by age group", "Evaluation, results, failure cases", "Re-run the New York check", "Slides 13-16"],
       ["Rohith", "Testing and Responsible AI", "Add one automated test for sign in or bad input", "Limitations, Responsible AI, resources", "Run all tests and record results", "Slides 17-20"]],
      [0.12, 0.17, 0.2, 0.18, 0.2, 0.13])
p("<b>Note:</b> project roles and speaking parts are not the same for Tanusree and Arya. Tanusree builds the website side but presents solution, AI and architecture. Arya owns the model side but presents technologies, website and demo. Both should study each other's page.")
p("These tasks are a plan. In your contribution log write only what you really did.")

# ---------------------------------------------------------------- the project
h1("2. The project in simple words")
p("Some diabetic patients cannot go straight home from hospital. They need a nursing home or rehab, and arranging it takes days. Our website estimates <b>on the day of admission</b> who is likely to need one, explains why, and helps staff start planning early.")
h2("Why the question changed from Phase I to Phase II")
table([["", "Phase I", "Phase II"],
       ["Question", "Who will come back within 30 days?", "On admission day, who will need a nursing home or rehab?"],
       ["Information used", "The whole hospital stay", "Only what is known at admission"],
       ["What staff can do", "Not clear", "Start finding a place"]], [0.2, 0.34, 0.46])
p("What Phase I showed: different models gave very similar results; a high accuracy score hid that almost nobody was flagged; and the warning level changed who was flagged much more than the model did. The patients, data and goal of safer discharge stay the same, so Phase II continues Phase I.")
h2("Real-life example (made up)")
p("Mrs. Thomas is 85, has diabetes and comes to emergency after a fall. Days later she is ready to leave but cannot manage at home, so she waits in a hospital bed. With the website, the nurse sees a high chance on day one and starts planning: tell a case manager, ask a therapist to check what she can do, and find out who can help at home. We have <b>not</b> tested whether this shortens real waits; that is the aim.")

h1("3. How it works, from start to finish")
diagram()
table([["Step", "What happens", "Where in the code"],
       ["1. Sign in", "Password is checked; a session starts", "accounts.py: login"],
       ["2. Add patients", "Upload a list, type one patient, or search by number", "app.py: board, predict, patient"],
       ["3. Check", "Missing columns, bad numbers and very large files get a clear message", "app.py: board"],
       ["4. Prepare", "Details become the same 76 numeric columns used in training", "features.py: build"],
       ["5. Predict", "XGBoost gives a score; calibration turns it into a chance", "app.py: risk"],
       ["6. Explain", "SHAP picks the facts that moved the score most", "app.py: explain"],
       ["7. Rank", "Highest chance first", "app.py: board"],
       ["8. Plan", "Staff arrange, check and mark steps done; saved for the team", "care.js; accounts.py: save_plan"]], [0.17, 0.5, 0.33])
p("<b>Chance labels:</b> High is 44% or more (twice the average of 22%). Above average is 22% or more. Anything lower is Below average.")

# ---------------------------------------------------------------- data and AI
h1("4. Data and AI model")
h2("Data")
bl("Main data: public UCI set <i>Diabetes 130-US Hospitals</i>, 1999 to 2008. File: <b>data/raw/diabetic_data.csv</b>.",
   "Target: went to a facility (hospital transfer, skilled nursing, rehab, long-term care) or went home. Deaths, hospice and leaving against advice are removed.",
   "Split <b>by patient</b>, so nobody is in two parts: 65,673 for training, 14,200 for validation, 14,049 for testing.",
   "Only admission-day facts: age, gender, race, insurance, how they arrived, specialty, diagnosis, earlier visits and stays. Lab counts, medicines and length of this stay are left out, and a test checks this.",
   "Second check: New York public records, 2021 to 2023 (train 2021, adjust 2022, test 37,675 patients from 2023). It is a separate, simpler model.")
h2("Models")
table([["Method", "Simple meaning", "Score"],
       ["Age alone", "Oldest first. The simple rule to beat", "0.70"],
       ["Logistic regression", "Adds up a weight for each fact", "0.77"],
       ["Random forest", "Many separate decision trees vote", "0.78"],
       ["XGBoost (chosen)", "Trees built one after another, each fixing earlier mistakes", "0.78"]], [0.24, 0.64, 0.12])
p("The score is <b>ROC-AUC</b>: take one patient who needed a facility and one who went home; how often does the first get the higher score? 0.5 is guessing, 1 is perfect. It is <b>not</b> accuracy. XGBoost's likely range is 0.768 to 0.788.")
h2("Ideas you must be able to explain")
bl("<b>Calibration (isotonic regression):</b> makes percentages honest. Of many patients given 70%, about 70 in 100 should need a facility. Here it changed very little because the chances were already close.",
   "<b>SHAP:</b> shows how much each fact pushed one patient's score up or down. It explains the model, not medical cause. Age matters far more than anything else.",
   "<b>Class imbalance:</b> only 22% need a facility. We tried class weights and SMOTE (making artificial examples). Neither improved the ranking, so we used neither.",
   "<b>Not AI:</b> suggested appointments and early steps follow fixed rules in care.js.")

h1("5. Results, mistakes and limits")
p("<b>In everyday words:</b> if staff can plan for 30 of every 300 patients, our list reaches about <b>28 of every 100</b> who need a facility. Oldest first reaches 20, random reaches 10.")
h2("What each block of information adds (score)")
p("Basic admission details 0.73. Add earlier visits and stays: 0.74. Add diagnosis and specialty: 0.78. The diagnosis in this data is recorded for the whole stay, so on day one the real score may be nearer 0.74.")
h2("If information is missing or wrong")
table([["Situation", "Score"], ["Everything present", "0.777"], ["Insurance not recorded", "0.768"], ["No earlier history", "0.770"], ["Age wrong by up to 10 years", "0.758"], ["Diagnosis and specialty not yet known", "0.736"]], [0.75, 0.25])
h2("Right and wrong cases")
bl("Right, flagged: a very old patient with long earlier stays.", "Right, not flagged: a middle-aged patient with no earlier stays.",
   "Missed: a younger patient the model scored low.", "False alarm: an older patient who went home.",
   "Cause of mistakes: the model leans on age and knows nothing about walking ability, the home or family help.")
h2("Fairness: share of facility needs found")
table([["Group", "Found"], ["African American / Caucasian", "56% / 72%"], ["Male / Female", "59% / 74%"], ["Under 50 / 50-69 / 70 and over", "9% / 32% / 86%"], ["New York: Hispanic / non-Hispanic", "33% / 75%"]], [0.75, 0.25])
p("Training again without race gave about the same score (0.778). We report these gaps; we have not fixed them.")
h2("Cost")
p("Ordinary Windows laptop, no graphics card. Training XGBoost takes about 1.4 seconds. One prediction with reasons takes about 2.5 milliseconds. The model file is 0.5 MB. No paid service.")

# ---------------------------------------------------------------- tech and code
h1("6. Technologies and where they are used")
table([["Technology", "What it does for us", "Where"],
       ["Python", "Language for data, model and server", "code/"],
       ["pandas, NumPy", "Load and shape the data", "common.py, features.py"],
       ["scikit-learn", "Splitting, other models, calibration, scores", "run_postacute.py"],
       ["XGBoost", "The chosen model", "run_postacute.py"],
       ["imbalanced-learn", "SMOTE experiment", "run_postacute.py"],
       ["SHAP", "Reasons for each result", "app.py, run_postacute.py"],
       ["joblib", "Save and load the trained model", "models/postacute_model.joblib"],
       ["Flask", "Web server and its addresses (API)", "code/postacute/app.py"],
       ["HTML, CSS", "Pages and their look", "static/index.html, ui.css"],
       ["JavaScript", "What happens when you click", "static/app.js, care.js, auth.js"],
       ["Chart.js", "Graphs on the Results page", "static/app.js"],
       ["SQLite", "Database in one file", "accounts.py, data/desk.db"],
       ["Werkzeug", "Password hashing", "accounts.py"],
       ["pytest", "Automated tests (46 pass)", "tests/"],
       ["pptxgenjs, python-docx", "Build the slides and the report", "build_deck_final.js, build_report.py"]], [0.22, 0.45, 0.33])

h1("7. Where the code is")
table([["File (in code/ unless shown)", "What is inside"],
       ["common.py", "load (data and patient split), _icd (groups diagnosis codes)"],
       ["run_experiments.py", "Phase I: copy of the published method, imbalance and fairness tests"],
       ["postacute/features.py", "history (earlier stays only), build (admission-day columns)"],
       ["postacute/run_postacute.py", "Training, comparison, calibration, age and group checks, SHAP, saving"],
       ["postacute/evaluate_system.py", "Right and wrong cases, missing-information tests, cost"],
       ["postacute/run_ny.py", "New York 2021-2023 check"],
       ["postacute/app.py", "Server: scoring, search, upload, comparison"],
       ["postacute/accounts.py", "Sign in, roles, lockout, shared plans and bookings"],
       ["postacute/static/", "index.html, ui.css, app.js (predict, worklist, results), care.js (home, appointments, steps), auth.js (sign in, admin)"],
       ["tests/ (top folder)", "test_postacute.py, test_accounts.py, test_all.py (Phase I)"],
       ["results/postacute/ (top folder)", "Saved result numbers (JSON files)"],
       ["samples/ (top folder)", "input.csv and output.json examples"]], [0.33, 0.67])

# ---------------------------------------------------------------- one page per person


# what is in each person's area: summary, technologies, what was built and how
WORK = {
    "Venu": ("Venu's area is the research: what we studied first, what we learned, and why the project changed direction.",
             "Python, pandas, scikit-learn, XGBoost, imbalanced-learn (SMOTE), SHAP",
             [("Phase I question", "Can we predict which diabetic patients return to hospital within 30 days?"),
              ("Copy of a published study", "We rebuilt its steps ourselves: clean the records, turn words into numbers, train four models and compare them with the published scores."),
              ("Imbalance and fairness test", "Few patients return, so we tried class weights, SMOTE and a lower warning level, and checked who was flagged in each group."),
              ("What we learned", "Models were close to each other. The warning level changed who was flagged far more than the model did, and a warning gave staff no clear action."),
              ("Why it matters now", "These findings led to the Phase II question: on admission day, who will need a facility?")]),
    "Arya": ("Arya's area is the AI model: how a patient record becomes a chance with reasons.",
             "pandas, NumPy, scikit-learn, XGBoost, SHAP, joblib",
             [("Data preparation", "Takes only admission-day facts and earlier visits, and turns them into 76 numbers. Lab results, medicines and discharge details are left out."),
              ("Three models", "Logistic regression, random forest and XGBoost learn from 65,673 admissions and are compared on 14,049 they never saw."),
              ("Chosen model", "XGBoost builds 300 small trees one after another, each correcting the earlier ones."),
              ("Calibration", "A second small step, fitted on separate data, makes the percentage match how often it really happens."),
              ("Reasons", "SHAP gives every fact a push up or down for one patient; the strongest ones are shown."),
              ("Saving", "The finished model is saved in one file that the website loads when it starts.")]),
    "Tanusree": ("Tanusree's area is the website: how staff use the model and plan the next steps.",
                 "Flask, HTML, CSS, JavaScript, Chart.js, SQLite",
                 [("Pages", "Home shows today, Predict checks one patient, Worklist ranks many, Appointments, Results and Admin."),
                  ("Connection", "The page sends details to an address on the Flask server; the server prepares them, asks the model and sends the answer back."),
                  ("Finding a patient", "Search by number, or filter by chance, age, how they arrived and diagnosis."),
                  ("Uploading a list", "A CSV file is checked first; good files are scored and sorted, highest chance first."),
                  ("Saving a patient", "Save to worklist adds the patient on screen; the server scores them and every staff member sees them."),
                  ("Planning", "Three early steps (case manager, therapy check, family support) are arranged, checked and marked done."),
                  ("Practice appointments", "Suggested by fixed rules, not by AI. No real doctor is contacted.")]),
    "Riyaz": ("Riyaz's area is testing how good the system really is, and where it fails.",
              "Python, pandas, scikit-learn, XGBoost",
              [("Simple-rule comparison", "Our list is compared with oldest first, age 75 or older, and transfer from another facility."),
               ("What each part adds", "Information is added block by block to see how much the score improves."),
               ("Right and wrong cases", "One typical case of each kind is picked by a rule, not by hand, and its reasons are examined."),
               ("Missing information", "Facts are removed or changed on purpose to see how much the score drops."),
               ("Group check", "How many facility needs are found for each age, gender and race group."),
               ("Newer data", "A separate model on New York records tests whether the idea still holds in 2023.")]),
    "Rohith": ("Rohith's area is keeping the system safe, reliable and responsible.",
               "Flask, SQLite, Werkzeug, pytest",
               [("Accounts", "Every person signs in. An administrator adds staff and can turn accounts off."),
                ("Passwords", "Only a scrambled form (a salted hash) is stored."),
                ("Protection", "Lockout after wrong tries, sign out when idle, and a security token on every change."),
                ("Shared records", "Plans and bookings are stored in the database, and two people cannot take the same time."),
                ("Automated tests", "46 tests check data rules, the model, the website addresses and security."),
                ("Responsible AI", "Fairness gaps are reported, reasons are shown, and a person always decides.")]),
}


# role, responsibilities, step-by-step explanation, links to the others, one-minute answer
ROLE = {
    "Venu": dict(
        role="You are the person who explains why this project exists. You connect the Phase I research to the Phase II system and keep the written documents correct.",
        duties=["Know the Phase I study and its findings.", "Explain why the question changed.", "Keep the report, README and phase notes accurate.", "Introduce the project to the class."],
        steps=["The public hospital records are loaded, and visits that ended in death or hospice are removed.",
               "Each visit is labelled: did the patient come back within 30 days, yes or no.",
               "Words such as race, specialty and diagnosis are turned into numbers, because models only read numbers.",
               "The patients are divided into groups for learning, adjusting and testing.",
               "Four models are trained: logistic regression, random forest, XGBoost and a small neural network.",
               "Their scores are compared with the published study. Ours are close but not identical.",
               "Class weights, SMOTE and a lower warning level are tried, and we check who gets flagged in each group.",
               "The weak points found here shaped the Phase II question."],
        links="You hand the story to the rest of the team: Tanusree presents the solution that answers your question, and Riyaz shows whether it worked.",
        say="In Phase I we tried to predict return within 30 days. Models were similar, the warning level mattered most, and staff had no clear action. So in Phase II we predict, on admission day, who will need a nursing home or rehab."),
    "Arya": dict(
        role="You are the person who explains the intelligence of the system: what goes into the model, how it learns and what comes out.",
        duties=["Know which information the model is allowed to use.", "Explain how the three models were compared and why XGBoost was chosen.",
                "Explain calibration and SHAP in simple words.", "Be able to re-run training."],
        steps=["The records are loaded and each patient is labelled: facility or home.",
               "Only facts known on admission day are kept. Earlier visits of the same patient are counted.",
               "Text facts become yes or no columns, giving 76 numbers per record.",
               "Patients are split so that nobody appears in both training and testing.",
               "Logistic regression, random forest and XGBoost are trained on the training patients.",
               "XGBoost is chosen. A calibration step is fitted on the validation patients.",
               "The model is tested on patients it never saw, giving a score of 0.78.",
               "The model, calibration and column names are saved together in one file."],
        links="Your saved file is what Tanusree's website loads. Riyaz tests how good your model is.",
        say="The model learns from past admissions using only first-day facts. We compared three methods, chose XGBoost, made its percentages honest with calibration, and use SHAP to show the reasons."),
    "Tanusree": dict(
        role="You are the person who explains how a member of staff actually uses the system and how the screen talks to the model.",
        duties=["Know every page of the website.", "Explain how details travel from the screen to the model and back.", "Keep the demo guide up to date.", "Check that the demo runs before class."],
        steps=["The program starts, loads the saved model and opens a web server on this computer.",
               "The browser shows the sign in screen. Nothing else works until you sign in.",
               "On Predict, you choose details or search a patient number.",
               "The page sends the details to the server as a small text message (JSON).",
               "The server prepares the numbers, asks the model, and asks SHAP for the reasons.",
               "The page shows the chance, a High / Above average / Below average label, the reasons and a next step.",
               "On the Worklist, a whole list is scored and sorted with the highest chance first.",
               "Staff arrange the early steps. These are saved in the database so the whole team sees them."],
        links="You use Arya's saved model and Rohith's sign in. What staff see on screen comes from your part.",
        say="Staff sign in, find or upload patients, and the Flask server returns a chance with reasons. The team then ranks patients and plans the next steps."),
    "Riyaz": dict(
        role="You are the person who answers the question: how do we know it works, and when does it fail?",
        duties=["Know the main result numbers and what they mean.", "Explain the comparison with simple rules.", "Explain the right and wrong cases and their causes.", "Report unfair gaps honestly."],
        steps=["Take the 14,049 test admissions, where the real outcome is already known.",
               "Give every one a chance with the model.",
               "Sort them and count how many real facility cases are near the top.",
               "Do the same with age alone and compare: 28 against 20 of every 100.",
               "Add information block by block to see what each part contributes.",
               "Pick one typical right case and one typical wrong case of each kind and read their reasons.",
               "Count the results separately for each age, gender and race group.",
               "Repeat the idea on newer New York records."],
        links="You test Arya's model, and your limits feed into Rohith's Responsible AI slide.",
        say="Our list finds more of the right patients than going by age, but the gain is modest. It leans on age, misses some groups more than others, and was weaker on newer data."),
    "Rohith": dict(
        role="You are the person who explains why the system can be trusted as a student project, and why it is not ready for a real hospital.",
        duties=["Explain sign in and password protection.", "Run the automated tests.", "Explain fairness, privacy and safety risks.", "Explain cost and what real use would need."],
        steps=["The first administrator account is created on the server computer.",
               "The administrator adds staff accounts. Passwords are stored only in scrambled form.",
               "At sign in the password is checked. Five wrong tries lock the account for 15 minutes.",
               "Every request is checked: signed in, security token present, and allowed for that role.",
               "Plans and bookings are saved with the name of the person who made them.",
               "The automated tests check these rules and the model rules.",
               "Risks are written down: unfair gaps, old data, no audit, database not encrypted."],
        links="Your protection surrounds Tanusree's website, and you use Riyaz's fairness results.",
        say="Only signed-in staff can use it, passwords are hashed and tests check the rules. It supports staff and does not decide. It is not approved for real patient data."),
}


def person(name, role, slides, files, know, qa, task, command=None):
    h1(f"{name}: {role}", new_page=True)
    summary, tech, built = WORK[name]
    info = ROLE[name]
    p(summary)
    h2("Your role")
    p(info["role"])
    bl(*info["duties"])
    p(f"<b>Presents:</b> {slides}")
    p(f"<b>Technologies:</b> {tech}")
    h2("What was built in this area, and how")
    table([["Part", "Explanation"], *built], [0.24, 0.76])
    h2("How your part works, step by step")
    story.extend(Paragraph(t, BUL, bulletText=f"{i}.") for i, t in enumerate(info["steps"], 1))
    h2("How it connects to the others")
    p(info["links"])
    h2("Your one-minute explanation")
    p(info["say"])
    h2("Your code")
    table([["Where to look", "What it does"], *files], [0.42, 0.58])
    h2("What you need to know")
    bl(*know)
    h2("Questions you may get")
    for q, a in qa:
        p(f"<b>{q}</b><br/>{a}")
    h2("Your task")
    p(task)
    if command:
        p(f"<font face='Courier'>{command}</font>")


h1("8. Each person's role and work", new_page=True)
p("Each section has the same layout: your role, what was built, how it works step by step, a one-minute explanation, where the code is, what to know, likely questions and your task. "
  "\"What was built\" describes the project, not who typed it; the code was developed with an AI assistant. Line numbers are approximate.")
h2("Everyone at a glance")
table([["Member", "Area, in one line", "Technologies"], *[[n, {"Venu": "Research: Phase I findings and why the question changed", "Arya": "AI model: from patient record to chance and reasons", "Tanusree": "Website: how staff use the model and plan next steps", "Riyaz": "Evaluation: how good it is and where it fails", "Rohith": "Security, testing and Responsible AI"}[n], WORK[n][1]] for n in ("Venu", "Arya", "Tanusree", "Riyaz", "Rohith")]],
      [0.13, 0.52, 0.35])

person("Venu", "research and documentation", "slides 1-4 (introduction and Phase I)",
       [["run_experiments.py, line 168", "Phase I copy of Emi-Johnson and Nkrumah (2025)"],
        ["run_experiments.py, line 190", "Imbalance methods and fairness"],
        ["PHASE_I.md, PHASE_II.md, DATA.md", "Short descriptions of both phases and the data"],
        ["common.py, line 84 (load)", "Data loading and patient split, reused in Phase II"]],
       ["Published against ours (score): logistic regression 0.642 / 0.667, random forest 0.630 / 0.674, XGBoost 0.667 / 0.680, neural network 0.579 / 0.654. Close, not exact.",
        "Splitting by hospital visit can put one patient in both training and testing. We split by patient.",
        "Why the question changed: see section 2. Learn it in your own words."],
       [("Why did you change the question?", "Readmission was hard to predict, the answer came late and gave staff no clear action."),
        ("Is Phase II connected to Phase I?", "Yes: same kind of records, same patient split and the same goal. Phase I limits shaped the design.")],
       "Re-run Phase I. Then train the Phase II model on 25%, 50% and 100% of the training patients and compare on the same test patients. This experiment is not written yet. Copy results/ first, because the script overwrites saved results.",
       "python code/run_experiments.py")

person("Arya", "AI model and system architecture", "slides 9-12 (technologies, website, live demo). Study Tanusree's page too.",
       [["features.py, line 24 (history)", "Counts only the same patient's earlier visits"],
        ["features.py, line 37 (build)", "Turns one record into 76 numbers"],
        ["run_postacute.py, lines 32-70", "The three models and how they are compared"],
        ["run_postacute.py, line 88", "Final model and calibration"],
        ["run_postacute.py, line 121", "Saves the model file"],
        ["app.py, lines 38 and 60", "Gets a chance and the SHAP reasons"]],
       ["Training happens once; the website only loads the saved file.",
        "Training and the website use the same build function, so inputs match.",
        "Settings: 300 trees, depth 4, learning rate 0.05.",
        "Learn calibration, SHAP and class imbalance from section 4."],
       [("Why XGBoost if random forest is about the same?", "They are nearly tied. XGBoost was slightly ahead on a second score (precision-recall) and works well with SHAP."),
        ("How do you stop the model seeing the future?", "Only admission facts and earlier visits are used, and a test checks the column list.")],
       "Re-train and write down the three scores. Check them against the slides and report. Note: this overwrites the saved model and result files, so copy the folders models/ and results/ first.",
       "python code/postacute/run_postacute.py")

person("Tanusree", "website and integration", "slides 5-8 (solution, AI, architecture, workflow). Study Arya's page too.",
       [["app.py, line 111 (patient)", "Search by patient number"],
        ["app.py, line 152 (board)", "Checks an uploaded list, scores and ranks it"],
        ["app.py, line 187 (predict)", "Scores one patient from the form"],
        ["static/app.js, lines 95-130", "Filters, search and the live estimate"],
        ["static/care.js, line 23 (recommend)", "Rules for suggested appointments"],
        ["static/auth.js", "Sign in screen and admin page"],
        ["accounts.py, line 233 (save_plan)", "Saves a care plan for the team"]],
       ["The browser sends details to the server as JSON; the server sends back the chance and reasons.",
        "Pages: Home, Predict, Worklist, Appointments, Results, Admin.",
        "Appointments are practice only. Nobody is contacted.",
        "Save to worklist on Predict adds a patient to the shared list. A typed patient gets a number starting 900000. Remove them from their Worklist panel.",
        "Limit: demo list and uploaded files count earlier stays only from the rows in that file."],
       [("How do the website and the model connect?", "Through Flask. The page calls an address such as /api/predict and shows the reply."),
        ("What if a bad file is uploaded?", "The server names the missing columns or bad rows and does not score them.")],
       "Run the demo, note one problem or unclear wording, fix it, and add sign in and patient search to DEMO.md.",
       "python code/postacute/app.py")

person("Riyaz", "evaluation", "slides 13-16 (results, examples, strengths and limits)",
       [["run_postacute.py, line 80", "What each block of information adds"],
        ["run_postacute.py, line 105", "Results for each age, gender and race group"],
        ["evaluate_system.py, line 44", "Right and wrong cases"],
        ["evaluate_system.py, line 67", "Missing or wrong information"],
        ["app.py, line 133 (compare)", "Model against simple rules"],
        ["run_ny.py, line 110 (main)", "New York check"]],
       ["Learn section 5 well, especially 28, 20 and 10.",
        "The test patients were never used to train.",
        "New York score is 0.72 against 0.69 for age alone. The gain is smaller.",
        "An old model on 2023 patients still scored 0.71 with shared facts, but predicted 22% when 19% happened."],
       [("Is 28 out of 100 low?", "Only 30 of 300 are picked and about 66 of 300 need a facility, so a perfect list could reach about 45."),
        ("Why were some groups missed more?", "Age drives the score and one cut-off is used for everyone. We have not fixed this.")],
       "Make a small chart of the results by age group. For the New York check you need the downloaded files (see README.md). Both scripts below overwrite saved results, so copy results/ and models/ first.",
       "python code/postacute/evaluate_system.py")

person("Rohith", "testing and Responsible AI", "slides 17-20 (Responsible AI, cost, next steps, closing)",
       [["accounts.py, line 72 (guard)", "Blocks requests without sign in"],
        ["accounts.py, line 121 (new_user)", "Creates accounts; passwords are hashed"],
        ["accounts.py, line 166 (login)", "Locks after 5 wrong tries"],
        ["tests/test_accounts.py", "Security tests"],
        ["tests/test_postacute.py", "Model, data and website tests"],
        ["SECURITY.md", "Security notes"]],
       ["Password at least 10 characters. Lock lasts 15 minutes. Sign out after 30 minutes idle.",
        "Cookie is hidden from scripts; changes also need a security token (CSRF).",
        "The first administrator can be made only on the server computer.",
        "The database file is not encrypted and nothing has been audited: no real patient data.",
        "The prediction log keeps counts, not patient details. The staff activity list does note which record was changed.",
        "A person decides. A low score must never be used to refuse help."],
       [("How are passwords protected?", "Only a salted hash is stored, so the real password is not saved."),
        ("Can a hospital use this today?", "No. It needs recent local data, testing with staff, a security review and approval.")],
       "Add one test (check first what is already covered), run all tests and record the result.",
       "python -m pytest tests -q")

# ---------------------------------------------------------------- run, demo, checklist
h1("9. Run it and give the demo", new_page=True)
p("From the project folder (first time only):")
p("<font face='Courier'>pip install -r requirements.txt</font>")
p("Start, then open http://127.0.0.1:8502 and sign in before class. On a new computer you create the first administrator account yourself.")
p("<font face='Courier'>python code/postacute/app.py</font>")
table([["Step", "Do this", "Say this"],
       ["1", "Home", "Staff see who needs attention today."],
       ["2", "Predict, then Younger, planned visit", "A younger planned visit has a very low chance."],
       ["3", "Older, emergency", "At 85, emergency, injury: about 77%. The average is 22%."],
       ["4", "Point at Why", "It gives reasons, not only a number."],
       ["5", "Type 78538998, Find patient", "We can look up a record. This one is over 95%."],
       ["6", "Worklist, open that patient", "Highest chance first."],
       ["7", "Arrange a step, then confirm", "The team arranges, checks and marks it done."]], [0.08, 0.37, 0.55])
p("<b>If the demo fails:</b> stay calm and use the screenshot on the live demonstration slide.")

h1("10. Words to know")
table([["Word", "Meaning"], ["Model", "A program that learned patterns from past examples"], ["Feature", "One fact given to the model, such as age"],
       ["Training / test", "Data to learn from / data kept aside to check"], ["API", "An address the web page calls to ask the server for something"],
       ["Hash", "A scrambled form of a password that cannot be read back"], ["Calibration", "Making stated percentages match what happens"]], [0.25, 0.75])

h1("11. Before submitting")
bl("Create the GitHub repository (not done yet). Leave out data/desk.db and data/secret.key.",
   "Each member commits their own work and writes their own log (CONTRIBUTION_LOG_TEMPLATE.md).",
   "Fix old statements: the technical report still says there is no login; README says 34 tests and four pages.",
   "Check that the Phase I documents were submitted (literature comparison, reproduction report, research paper).",
   "Practise the talk with a timer. Say openly that an AI assistant (Claude) helped build the code, analysis and slides. The team must understand and check it.")


def footer(c, d):
    c.setFont("Helvetica", 8)
    c.setFillColor(colors.grey)
    c.drawString(16 * mm, 10 * mm, "Group 3 preparation guide")
    c.drawRightString(A4[0] - 16 * mm, 10 * mm, str(d.page))


SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                  title="Group 3 Project Preparation Guide").build(story, onFirstPage=footer, onLaterPages=footer)
print("wrote", OUT)

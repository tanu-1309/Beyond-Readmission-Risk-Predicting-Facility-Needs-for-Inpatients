// Final presentation: cream and lavender healthcare style. Also writes Presentation_Script_Final.md from the speaker notes.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const IMG = (f) => path.join(ROOT, "deck_assets_pa", f);
const json = (f) => JSON.parse(fs.readFileSync(path.join(ROOT, "results/postacute", f), "utf8"));
const R = json("postacute_results.json"), C = json("compare.json"), E = json("system_eval.json");
const f2 = (x) => (+x).toFixed(2);

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: "Century Gothic", bodyFontFace: "Century Gothic" };
pres.title = "Beyond Readmission Risk: Predicting Facility Needs for Inpatients Group 3";
const INK = "333333", GREY = "777777", LAV = "B4A2EE", PALE = "EEE9FD", LINE = "B4A2EE", BG = "FEFAF3";
const frame = () => ({ rect: { x: 0.55, y: 0.45, w: 12.23, h: 6.6, fill: { color: BG, transparency: 100 }, line: { color: LAV, width: 3, dashType: "lgDash" } } });
const art = (name, x, y, w) => ({ image: { path: IMG("c_" + name + ".png"), x, y, w, h: w } });
// each layout carries the frame and two corner drawings
const CORNERS = [["magnify", "thermo"], ["stetho", "kit"], ["clipboard", "pills"], ["hospital", "bottle"], ["mask", "plus"]];
CORNERS.forEach(([a, b], i) => pres.defineSlideMaster({
  title: "PLAIN" + i, background: { color: BG },
  slideNumber: { x: 6.2, y: 6.6, w: 0.9, h: 0.3, fontSize: 11, color: GREY, align: "center" },
  objects: [frame(), art(a, 0.08, 0.12, 1.05), art(b, 12.15, 6.2, 1.05),
    { placeholder: { options: { name: "title", type: "title", x: 1.25, y: 0.7, w: 10.8, h: 0.75, fontSize: 30, bold: true, color: INK, align: "center", valign: "middle", margin: 0 }, text: "" } }],
}));
pres.defineSlideMaster({ title: "COVER", background: { color: BG }, objects: [frame(),
  { image: { path: IMG("c_heart.png"), x: 0, y: 3.55, w: 5.0, h: 3.94 } },
  art("plus", 2.05, 0.2, 0.7), art("mask", 11.6, 0.35, 1.5), art("kit", 11.45, 5.75, 1.5), art("stetho", 0.35, 0.75, 1.2)] });

const script = [];
function slide(title, who, notes) {
  const s = pres.addSlide({ masterName: "PLAIN" + (script.length % CORNERS.length) });
  s.addText(title, { placeholder: "title" });
  s.addNotes(notes);
  script.push({ title, who, notes });
  return s;
}
const txt = (s, t, o) => s.addText(t, Object.assign({ isTextBox: true, margin: 0, color: INK, fontSize: 20, valign: "top" }, o));
// each item is a sentence, or [lead word, rest]
const bullets = (s, items, o) => {
  const runs = [];
  items.forEach((it) => {
    const [lead, rest] = Array.isArray(it) ? it : [null, it];
    if (lead) runs.push({ text: lead + ": ", options: { bullet: true, bold: true } });
    runs.push({ text: rest, options: { bullet: !lead, breakLine: true } });
  });
  txt(s, runs, Object.assign({ x: 1.25, y: 1.75, w: 10.8, h: 4.75, paraSpaceAfter: 14, fontSize: 18 }, o));
};
const shot = (s, name, x, y, w, alt) => s.addImage({ path: IMG(name + ".png"), x, y, w, h: (w * 780) / 1280, altText: alt });

let s;
// 1
s = pres.addSlide({ masterName: "COVER" });
txt(s, "Beyond Readmission Risk: Predicting Facility Needs for Inpatients", { x: 2.2, y: 1.15, w: 9.0, h: 1.7, fontSize: 40, bold: true, align: "center", valign: "middle" });
txt(s, "Early planning for after care", { x: 2.2, y: 3.05, w: 9.0, h: 0.45, fontSize: 20, color: GREY, align: "center" });
txt(s, "Group 3, Applied AI, Phase II", { x: 5.3, y: 4.35, w: 6.3, h: 0.4, fontSize: 16, bold: true, align: "center" });
txt(s, "Gavinnolla Tanusree Reddy\nVenu Gopal Reddy Jakku\nMohammad Riyaz\nRohith Nelluri\nArya Rajeshkumar Chauhan", { x: 5.3, y: 4.85, w: 6.3, h: 1.6, fontSize: 14, align: "center" });
let n = "Hello, we are Group 3. Our project is about patients in hospital. We ask one simple question: when this patient leaves hospital, will they go home, or will they need after care in a facility first?";
s.addNotes(n); script.push({ title: "Title", who: "Venu", notes: n });

// 2
s = slide("About the project", "Venu", "Here is a simple example. Mrs. Thomas is not a real patient, we made her up. She is 85. She falls at home and comes to the emergency room. After a few days the doctors say she can leave. But she cannot manage at home yet, and no after care place has been arranged. So she stays in a hospital bed and waits. If someone had started looking on day one, she might not have waited. Our website helps staff notice patients like her on the first day.");
bullets(s, [
  "Many patients can go home after a hospital stay, but some need after care in a facility first.",
  "Arranging that place takes time. When it starts late, the patient waits in a bed they no longer need.",
  "We wanted to help staff find these patients on the day they are admitted.",
  "The result is a working website: it estimates the chance, explains it, and helps the team plan the next steps.",
  "It is a student project built on public hospital records. It supports staff and does not decide anything for them.",
]);

// 3  requirement 1
s = slide("What we learned in Phase I", "Venu", "In Phase I our question was: which patients will come back to hospital within thirty days? We copied the method of a published study and tested it ourselves. We learned three things. Different models gave almost the same results. A high accuracy score can fool you, because the model hardly flagged anyone. And changing the warning level changed who was flagged much more than changing the model.");
txt(s, "We predicted return to hospital within 30 days, following a 2025 study (Emi-Johnson and Nkrumah).", { x: 1.25, y: 1.65, w: 10.8, h: 0.6, fontSize: 16, align: "center" });
txt(s, "Findings", { x: 1.25, y: 2.45, w: 5.1, h: 0.4, bold: true, fontSize: 22 });
txt(s, "Limitations", { x: 6.95, y: 2.45, w: 5.1, h: 0.4, bold: true, fontSize: 22 });
bullets(s, ["Different models gave very similar results.", "A high accuracy score hid that almost no one was being flagged.", "The warning level mattered more than the choice of model.", "Splitting the data carelessly puts the same patient in training and testing."], { x: 1.25, y: 3.0, w: 5.1, h: 3.5, fontSize: 16 });
bullets(s, ["Readmission is very hard to predict from these records.", "A warning gave staff no clear thing to do.", "It needed information from the whole stay, so it came too late.", "The data was old."], { x: 6.95, y: 3.0, w: 5.1, h: 3.5, fontSize: 16 });

// 4
s = slide("Why Phase II follows from Phase I", "Venu", "Why did our question change? In Phase I we asked who will come back within thirty days. That was hard to predict. It also used information from the whole hospital stay, so the answer came when the patient was already leaving. And a warning did not tell staff what to do. So in Phase II we ask: on the day of admission, who will need after care in a facility? Think of Mrs. Thomas. Saying she might come back one day does not give the care team a clear job. Saying she will probably need after care does: start looking for a place today. The patients, the kind of data and the goal of safer discharge stay the same.");
bullets(s, [
  ["No clear action", "we changed the question to one staff can act on: who will need a facility?"],
  ["Too late", "we only use what is known on the day of admission."],
  ["Warning level", "the team chooses how many patients it can handle, and we rank them."],
  ["Misleading accuracy", "we check how many real cases are found, compared with simply picking the oldest."],
  ["Same patient twice", "each patient is only in training or in testing, never both."],
  ["Old data", "we also tried the idea on New York hospital records from recent years."],
  ["Reused from Phase I", "the same kind of records, the patient split and the data loading code."],
]);

// 5  requirement 2
s = slide("Our solution", "Riyaz", "Our system does four things. It predicts the chance that a patient will need after care in a facility. It explains why. It puts today's patients in order, highest chance first. And it helps the team plan the next steps. For Mrs. Thomas, the care team would see a high chance on day one and could start planning straight away.");
bullets(s, [
  ["Predicts", "the chance that a new patient will need after care in a facility."],
  ["Explains", "which facts about the patient pushed that chance up or down."],
  ["Ranks", "today's patients, so the team knows who to start with."],
  ["Helps act", "suggests early steps, lets staff mark them arranged and checked, and books practice appointments."],
  ["Why it matters", "planning can begin days earlier, and the team spends its limited time on the right patients."],
]);

// 6  substantive AI
s = slide("The AI behind it", "Riyaz", "The AI is a program that learned from many past patients where we already knew what happened. We tried three kinds and chose XGBoost. It builds many small decision trees, and each new tree tries to fix the mistakes of the earlier ones. Calibration checks that the percentages are honest: out of many patients given 70 percent, about 70 in 100 should really need a facility. SHAP tells us which facts pushed the chance up or down. The suggested appointments are simple rules, not AI.");
bullets(s, [
  ["Learning from past cases", "the model studied many earlier admissions where we already knew where the patient went."],
  ["Models we compared", "logistic regression, random forest and XGBoost. XGBoost builds many small decision trees, each fixing the mistakes of the ones before."],
  ["Calibration", "isotonic regression checks that a stated chance matches what really happens."],
  ["Explanations", "SHAP shows how much each fact contributed to one patient's result."],
  ["Class imbalance", "most patients go home, so we tried class weights and SMOTE. Leaving the data as it was worked best."],
  ["Not AI", "appointment suggestions follow simple written rules."],
]);

// 7  requirement 3: architecture
s = slide("System architecture", "Riyaz", "This is how the parts connect. A staff member uses web pages in a browser. The pages send the patient's details to our server. The server checks the sign in and the details, prepares the data, and asks the model. The result and the reasons go back to the screen. The database keeps the team's plans and bookings. The bottom row shows training, which we did once. The server just loads the saved model.");
const box = (text, x, y, w, h, o) => s.addText(text, Object.assign({ shape: pres.ShapeType.roundRect, rectRadius: 0.1, x, y, w, h, fill: { color: PALE }, line: { color: LINE, width: 1.5 }, color: INK, fontSize: 13, align: "center", valign: "middle", margin: 4 }, o));
const head = (b, small) => [{ text: b, options: { bold: true, fontSize: 15, breakLine: true } }, { text: small, options: { fontSize: 11 } }];
const arrow = (x, y, w, h, both, flipV) => s.addShape(pres.ShapeType.line, { x, y, w, h, flipV: !!flipV, line: Object.assign({ color: INK, width: 1.5, endArrowType: "triangle" }, both ? { beginArrowType: "triangle" } : {}) });
const label = (t, x, y, w, o) => txt(s, t, Object.assign({ x, y, w, h: 0.25, fontSize: 11, color: GREY, align: "center" }, o));
box(head("Hospital staff", "doctor, care team, planner"), 1.25, 2.35, 1.7, 1.25);
box(head("Web pages", "HTML, CSS, JavaScript"), 3.75, 2.35, 2.2, 1.25);
box("", 6.75, 1.65, 3.2, 2.75, { fill: { color: "FFFFFF" } });
txt(s, "Flask server (Python)", { x: 6.75, y: 1.75, w: 3.2, h: 0.35, fontSize: 15, bold: true, align: "center" });
["Check sign in and details", "Prepare the data", "XGBoost model", "SHAP reasons"].forEach((t, i) => box(t, 6.95, 2.18 + i * 0.54, 2.8, 0.46, { fontSize: 12 }));
box(head("Database", "SQLite"), 10.65, 2.2, 1.45, 1.55, { shape: pres.ShapeType.can });
arrow(3.0, 2.97, 0.7, 0, true); label("uses", 2.95, 2.65, 0.8);
arrow(6.0, 2.97, 0.7, 0, true); label("details", 5.95, 2.65, 0.8); label("result", 5.95, 3.05, 0.8);
arrow(10.0, 2.97, 0.6, 0, true); label("saves", 9.95, 2.65, 0.7);
txt(s, "Done once: training the model", { x: 1.25, y: 4.65, w: 4.5, h: 0.35, fontSize: 15, bold: true });
[["Hospital records", "CSV files"], ["Clean and split", "by patient"], ["Train and compare", "three models"], ["Saved model", "joblib file"]].forEach(([b, t], i) => {
  const x = 1.25 + i * 2.07 + (i === 3 ? 0.14 : 0);
  box(head(b, t), x, 5.15, i === 3 ? 2.0 : 1.7, 0.95, { fill: { color: "FFFFFF" } });
  if (i < 3) arrow(x + 1.74, 5.62, i === 2 ? 0.43 : 0.29, 0);
});
arrow(8.6, 4.45, 0, 0.66, false, true); label("loaded by the server", 8.7, 4.65, 2.0, { align: "left" });

// 8  workflow
s = slide("Workflow: from admission to plan", "Riyaz", "Here are the steps for one patient. Sign in. Add the patient. The server checks the details. The model gives a chance and the reasons. Patients on the list are sorted. Then the team arranges the next steps and marks them done. For Mrs. Thomas that means telling a case manager, asking a therapist to check what she can do, and finding out who can help her at home.");
const STEPS = [["Sign in", "Staff member signs in with their own account"], ["Add patients", "Upload the day's admissions, or check one patient"], ["Check and prepare", "Server checks the details and formats them like the training data"],
  ["Predict and explain", "Model gives the chance; SHAP gives the reasons"], ["Rank", "A list of patients is sorted, highest chance first"], ["Plan and confirm", "Team arranges early steps, checks them and marks them done"]];
const POS = [[1.25, 1.75], [5.15, 1.75], [9.05, 1.75], [9.05, 4.1], [5.15, 4.1], [1.25, 4.1]];
STEPS.forEach(([h, d], i) => {
  const [x, y] = POS[i];
  s.addShape(pres.ShapeType.roundRect, { x, y, w: 3.0, h: 1.75, rectRadius: 0.14, fill: { color: PALE }, line: { color: LINE, width: 1.5 } });
  s.addText(String(i + 1), { shape: pres.ShapeType.ellipse, x: x + 0.18, y: y + 0.17, w: 0.48, h: 0.48, fill: { color: LAV }, color: INK, bold: true, fontSize: 15, align: "center", valign: "middle", margin: 0 });
  txt(s, h, { x: x + 0.76, y: y + 0.17, w: 2.14, h: 0.5, fontSize: 14, bold: true, valign: "middle" });
  txt(s, d, { x: x + 0.2, y: y + 0.8, w: 2.65, h: 0.85, fontSize: 12.5 });
});
const go = (x, y, shape) => s.addShape(shape, { x, y, w: 0.6, h: 0.42, fill: { color: LAV }, line: { color: LAV } });
go(4.4, 2.42, pres.ShapeType.rightArrow); go(8.3, 2.42, pres.ShapeType.rightArrow);
s.addShape(pres.ShapeType.downArrow, { x: 10.34, y: 3.56, w: 0.42, h: 0.48, fill: { color: LAV }, line: { color: LAV } });
go(8.3, 4.77, pres.ShapeType.leftArrow); go(4.4, 4.77, pres.ShapeType.leftArrow);
txt(s, "Plans and bookings are saved in the shared database, so the whole team sees them.", { x: 1.25, y: 6.08, w: 10.8, h: 0.35, fontSize: 13, color: GREY, align: "center" });

// 9
s = slide("Technologies we used", "Tanusree", "These are our tools. Python runs the model and the server. JavaScript runs the web pages. scikit-learn and XGBoost do the machine learning, and SHAP gives the reasons. Flask is the server, and SQLite is a small database kept in one file. All of them are free.");
const rows = [
  ["Programming", "Python for the model and server, JavaScript for the website"],
  ["Data handling", "pandas and NumPy"],
  ["Machine learning", "scikit-learn, XGBoost, imbalanced-learn (SMOTE), SHAP"],
  ["Server", "Flask, which provides the web service the pages talk to"],
  ["Website", "HTML, CSS and JavaScript, with Chart.js for graphs"],
  ["Database", "SQLite, a single-file database"],
  ["Security", "Werkzeug password hashing and HTTPS for network sharing"],
  ["Saving the model", "joblib"],
  ["Testing", "pytest"],
];
s.addTable([["Area", "What we used"], ...rows].map(([a, b], i) => [a, b].map((t, j) => ({ text: t, options: { bold: i === 0 || j === 0, color: INK, fill: { color: i === 0 ? LAV : i % 2 ? PALE : "FFFFFF" } } }))), { x: 1.25, y: 1.65, w: 10.8, colW: [2.7, 8.1], rowH: 0.46, fontSize: 14, valign: "middle", border: { type: "solid", color: "CFC5F2", pt: 0.75 } });

// 10
s = slide("Data and security", "Tanusree", "We used public hospital records with names removed. The patients in them had diabetes. The main set is from 130 hospitals in the United States and is old, so we also checked on newer records from New York. For safety, every person has their own sign in, passwords are scrambled before they are saved, and an account locks after too many wrong tries. It is still a student project, so real patient information should not go into it.");
txt(s, "Data", { x: 1.25, y: 1.7, w: 5.1, h: 0.4, bold: true, fontSize: 22 });
txt(s, "Security", { x: 6.95, y: 1.7, w: 5.1, h: 0.4, bold: true, fontSize: 22 });
bullets(s, ["Public research records from 130 US hospitals (1999 to 2008). All patients in them had diabetes.", "New York State hospital records (2021 to 2023) to check on newer patients.", "Records from other hospitals are included in these sets, but the website is not linked to any live hospital system."], { x: 1.25, y: 2.25, w: 5.1, h: 4.25, fontSize: 15 });
bullets(s, ["Every person has their own account.", "Passwords are stored hashed, never as plain text.", "An administrator adds or removes staff.", "Accounts lock after repeated wrong tries and sign out when idle.", "Not approved for real patient data."], { x: 6.95, y: 2.25, w: 5.1, h: 4.25, fontSize: 15 });

// 11
s = slide("The website", "Rohith", "This is our website. The home page shows who needs attention today. The worklist puts patients in order. The predict page checks one patient. There is also a page for practice appointments and a page showing how well the model works.");
shot(s, "now_home", 1.25, 1.75, 7.4, "Home page of the website");
bullets(s, ["Home shows what needs attention today.", "Worklist ranks patients.", "Find a patient by number or with filters.", "Appointments are for practice only.", "Light and dark mode, and larger text."], { x: 8.9, y: 1.8, w: 3.2, h: 4.5, fontSize: 15 });

// 12  requirement 4
s = slide("Live demonstration", "Arya", "Now the live demo. First I choose the older emergency example. It is like Mrs. Thomas: 85 years old, came through emergency, with an injury. The website shows about 77 percent, which is high. The average patient is 22 percent. Under Why we can see the reasons, and below that the suggested next step. Next I type patient number 78538998 and click Find patient. Then I open the worklist, open that patient and arrange one step.");
s.addImage({ path: IMG("final_predict.png"), x: 1.25, y: 1.55, w: 5.9, h: (5.9 * 1040) / 1280, altText: "Predict page with patient search, filters and a result" });
bullets(s, [
  ["Find", "type a patient number, or filter by chance, age, arrival and diagnosis."],
  ["Input", "the patient's details on admission day."],
  ["AI processing", "the same preparation as training, then the model and SHAP."],
  ["Output", "the chance, the reasons and a suggested next step."],
  ["Then", "open the worklist and arrange a step."],
], { x: 7.45, y: 1.7, w: 4.6, h: 4.7, fontSize: 15 });

// evaluation
const grid = (s, rows, o) => s.addTable(rows.map((r, i) => r.map((t, j) => ({ text: String(t), options: { bold: i === 0 || j === 0, color: INK, fill: { color: i === 0 ? LAV : i % 2 ? PALE : "FFFFFF" } } }))),
  Object.assign({ x: 1.25, w: 10.8, fontSize: 14, valign: "middle", border: { type: "solid", color: "CFC5F2", pt: 0.75 } }, o));
const note = (s, t, y) => txt(s, t, { x: 1.25, y, w: 10.8, h: 0.8, fontSize: 15, align: "center" });

s = slide("Compared with simpler methods", "Tanusree", "Is our model better than a simple rule? The score in this table shows how well a method puts patients in the right order. Half is guessing and one is perfect. Using age alone gets 0.70. Our model gets 0.78. In everyday words: if staff can only plan for 30 out of 300 patients, our list reaches about 28 of every 100 who need a facility. Picking the oldest reaches 20.");
grid(s, [["Method", "Ranking score (0.5 = guessing, 1 = perfect)"], ["Age alone (simple rule)", f2(C.age_auc)], ["Logistic regression", f2(R.models.LR.tuned.roc_auc)], ["Random forest", f2(R.models.RF.tuned.roc_auc)], ["XGBoost (chosen)", f2(R.models.XGB.tuned.roc_auc)]], { y: 1.75, colW: [4.4, 6.4], rowH: 0.55, fontSize: 16 });
note(s, "With room to plan for 30 of every 300 patients, our model reaches about 28 of every 100 who need a facility. Choosing the oldest reaches 20, and choosing at random 10.", 4.95);

const AB = R.ablation;
s = slide("What each part adds", "Tanusree", "Which information helps? We added it a little at a time. Basic admission details give 0.73. Earlier hospital visits give a small gain. Adding the diagnosis gives the biggest gain, up to 0.78. The diagnosis in this data is recorded for the whole stay, so on the first day the real score may be a bit lower.");
grid(s, [["Part", "What it adds"],
  ["Basic admission details", "Ranking score " + f2(AB["Demographics + admission details"].roc_auc)],
  ["+ earlier visits and stays", "Ranking score " + f2(AB["+ prior visits and earlier stays"].roc_auc)],
  ["+ diagnosis and specialty", "Ranking score " + f2(AB["+ working diagnosis and admitting specialty"].roc_auc) + " (may be optimistic on day one)"],
  ["Calibration", "No measurable change here; the chances were already close to reality"],
  ["SHAP", "Does not change the score; it gives staff the reasons"],
  ["Class weights and SMOTE", "Did not help, so we left them out"]], { y: 1.75, colW: [3.6, 7.2], rowH: 0.58, fontSize: 15 });

const KIND = { "found (true positive)": ["Right: flagged", "Very old, with long earlier stays"], "correctly left (true negative)": ["Right: not flagged", "Middle aged, no earlier stays"],
  "missed (false negative)": ["Wrong: missed", "Young, so the model scored them low"], "false alarm (false positive)": ["Wrong: false alarm", "Old age pushed the score up"] };
const order = Object.keys(KIND);
s = slide("Examples it got right and wrong", "Rohith", "The model is not always right. Here are four real test cases. It correctly flagged a very old patient and correctly left out a middle aged one. It missed a younger patient who did need a facility. And it raised a false alarm for an older patient who went home. The main reason is that it leans a lot on age, and it knows nothing about walking ability or family help.");
grid(s, [["Result", "Age", "Chance", "Likely reason"], ...order.map((k) => { const c = E.cases.find((x) => x.kind === k); return [KIND[k][0], c.age, Math.round(100 * c.risk) + "%", KIND[k][1]]; })], { y: 1.75, colW: [2.8, 1.4, 1.2, 5.4], rowH: 0.65, fontSize: 15 });
note(s, "Main cause of failures: age dominates the score, and the records do not describe mobility, the home or family support.", 5.35);

// 13
s = slide("Strengths and limitations", "Rohith", "What is good: it works from start to finish, explains each answer and beats using age alone. What is not so good: the improvement is modest. It misses African American patients and men more often than others. It helped less on newer New York records. It does not know what the patient's home is like. And we have only tested it on patients with diabetes.");
bullets(s, [
  ["Strength", "it works from sign in to a finished plan, and explains each result."],
  ["Strength", "it finds more of the right patients than simply starting with the oldest."],
  ["Limit", "the gain is real but modest."],
  ["Limit", "it misses African American patients and men more often than others."],
  ["Limit", "on newer New York records it helped less, and was weak for Hispanic patients."],
  ["Limit", "it knows nothing about the patient's home, mobility or family support."],
]);

s = slide("Responsible AI", "Arya", "We also thought about using AI responsibly. We checked different groups of people for unfair results. We used records without names. Every result shows its reasons. Most important, a person makes the decision. A low score must never be used to refuse someone help.");
bullets(s, [
  ["Fairness", "we checked results by age, gender and race, and report the gaps we found."],
  ["Privacy", "only public records with names removed; the prediction log keeps counts, not patient details."],
  ["Security", "sign in, hashed passwords, roles and lockout; not audited for real use."],
  ["Transparency", "every result shows its main reasons."],
  ["Reliability", "wrong files get a clear error, and automated tests check the system."],
  ["Possible misuse", "it must not be used to refuse care or a place; staff decide."],
]);

s = slide("Computers, cost and growth", "Arya", "It is cheap to run. An ordinary laptop is enough. Training takes about a second and a half, and one prediction takes a few thousandths of a second. For a real hospital we would need a stronger server and database, and a link to the hospital's records.");
bullets(s, [
  ["Hardware", "an ordinary laptop; no graphics card."],
  ["Training time", `about ${E.cost.XGBoost.train_seconds.toFixed(1)} seconds for the chosen model.`],
  ["Prediction time", `a few milliseconds for one patient; the model file is about ${E.resources.model_file_mb} MB.`],
  ["Cost", "all tools are free and open source; no paid AI service."],
  ["Limits to growth", "it runs on one computer with a development server and a single-file database."],
  ["For real use", "a production server, a larger database, backups and a link to hospital records."],
]);

// 14
s = slide("What comes next", "Arya", "Next we would use newer and richer data, make the results fairer between groups, test it with real discharge planners and add stronger security.");
bullets(s, ["Use richer and more recent hospital data.", "Reduce the differences between patient groups.", "Test it with real discharge planners.", "Add stronger security before any real use."], { h: 3.4 });
txt(s, "We used an AI assistant (Claude) to help build the code, analysis and slides. The team checked the work and is responsible for it.", { x: 1.6, y: 5.75, w: 10.1, h: 0.6, fontSize: 11, color: GREY, align: "center" });

// last slide: results and team roles
s = pres.addSlide({ masterName: "PLAIN4" });
s.addText("Thank You", { placeholder: "title" });
txt(s, "Results", { x: 1.25, y: 1.7, w: 4.3, h: 0.4, bold: true, fontSize: 20 });
bullets(s, ["Works from sign in to a finished plan.", "Planning for 30 of 300: finds 28 of every 100 who need a facility, against 20 by age.", "Ranking score 0.78, against 0.70 by age.", "A modest gain; some groups are missed more."], { x: 1.25, y: 2.3, w: 4.3, h: 3.5, fontSize: 15 });
txt(s, "Team roles", { x: 6.0, y: 1.7, w: 6.05, h: 0.4, bold: true, fontSize: 20 });
s.addTable([["Member", "Role"], ["Venu Gopal Reddy Jakku", "Research and documentation"], ["Arya Rajeshkumar Chauhan", "AI model and system architecture"], ["Gavinnolla Tanusree Reddy", "Website and integration"], ["Mohammad Riyaz", "Evaluation"], ["Rohith Nelluri", "Testing and Responsible AI"]]
  .map((r, i) => r.map((t, j) => ({ text: t, options: { bold: i === 0 || j === 0, color: INK, fill: { color: i === 0 ? LAV : i % 2 ? PALE : "FFFFFF" } } }))),
  { x: 6.0, y: 2.3, w: 6.05, colW: [2.9, 3.15], rowH: 0.52, fontSize: 12.5, valign: "middle", border: { type: "solid", color: "CFC5F2", pt: 0.75 } });
txt(s, "Questions?", { x: 1.25, y: 5.95, w: 10.8, h: 0.45, fontSize: 22, color: GREY, align: "center" });
const bye = "To sum up. The system works from start to finish. If staff can plan for 30 of 300 patients, it reaches about 28 of every 100 who need a facility, compared with 20 by age. The gain is modest, and some groups are missed more often. The table shows each member's role. For someone like Mrs. Thomas, we want planning to start on day one. We have not yet tested whether it shortens real waiting times. Thank you. Any questions?";
s.addNotes(bye); script.push({ title: "Thank you", who: "Arya", notes: bye });

(async () => {
  const out = path.join(ROOT, "Phase_II_Final_Presentation.pptx");
  await pres.writeFile({ fileName: out });
  const lines = ["# Final presentation script", "", "Deck: `Phase_II_Final_Presentation_v2.pptx`. Say it in your own words. **Check your time limit.** Who presents what is only a suggestion.", ""];
  // four slides each, in this order
  script.forEach((x, i) => { x.who = ["Venu", "Tanusree", "Arya", "Riyaz", "Rohith"][Math.floor(i / 4)]; });
  script.forEach((x, i) => lines.push(`## ${i + 1}. ${x.title} (${x.who})`, "", x.notes, ""));
  lines.push(...["## If you are asked", "", "**Why did you change the question from Phase I?** Readmission was hard to predict, the answer came late and it gave staff no clear action. Needing a facility is something staff can start arranging on day one.", "", "**Is Phase II still connected to Phase I?** Yes. Same kind of patients and records, same patient split, and the same goal of safer discharge. Our Phase I limitations shaped the new design.", "", "**Is 78 percent your accuracy?** No. 0.78 is a ranking score: how often a patient who needed a facility is scored above one who went home.", "", "**Why XGBoost if random forest is about the same?** They are nearly tied. XGBoost was slightly ahead on a second measure and works well with SHAP.", "", "**Can a hospital use it today?** No. It needs newer local data, testing with real staff, a security review and approval.", ""]);
  lines.push("## Team contributions (each person fills in their own)", ...["Tanusree", "Venu", "Riyaz", "Rohith", "Arya"].map((p) => `* ${p}: _to confirm_`), "");
  fs.writeFileSync(path.join(ROOT, "Presentation_Script_Final.md"), lines.join("\n"));
  console.log("wrote", out);
})();

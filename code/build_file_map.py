"""Every project file by phase and person (PDF), plus each member's upload commands (COMMITS.md).
Run from anywhere: python code/build_file_map.py"""
import fnmatch
import os
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import CondPageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parent.parent
OUT, CMDS = ROOT / "Group3_Who_Owns_Which_Files.pdf", ROOT / "COMMITS.md"
NAMES = ["Venu", "Arya", "Tanusree", "Riyaz", "Rohith"]
AREA = {"Venu": "Research and documentation", "Arya": "AI model and system architecture", "Tanusree": "Website and integration",
        "Riyaz": "Evaluation", "Rohith": "Testing and Responsible AI"}

# (phase, person, commit message, [files to upload]).  Order matters: it is the order of the commands.
COMMITS = [
    ("1", "Venu", "Add Phase I research notes and published-study reproduction",
     [".gitignore", "code/run_experiments.py", "results/expA_reproduction.json", "PHASE_I.md", "DATA.md"]),
    ("1", "Venu", "Add Phase I slides and scripts",
     ["Phase_I_Final_Presentation.pptx", "Phase_I_Final_Presentation.pdf", "Presentation_Script.md",
      "code/build_deck.js", "code/deck_data.py", "results/deck_data.json", "deck_assets/"]),
    ("1", "Arya", "Add Phase I data preparation and models",
     ["code/common.py", "code/train_final.py", "code/improve.py", "code/improve_v3.py", "code/explore_v3.py", "models/readmission_xgb.joblib",
      "models/readmission_v2.joblib", "models/readmission_v3.joblib", "results/improvement.json", "results/improvement_v3.json", "results/explore_v3.json"]),
    ("1", "Tanusree", "Add Phase I website and scoring service", ["code/web/", "code/service/__init__.py", "code/service/scorer.py", "code/service/clinical.py"]),
    ("1", "Riyaz", "Add Phase I evaluation and result charts",
     ["code/temporal_check.py", "code/service/localcheck.py", "results/temporal_check.json", "results/meta.json", "results/_xhash.txt",
      "results/shap_top15.csv", "results/shap_top10.png", "results/recall_by_strategy.png"]),
    ("1", "Rohith", "Add Phase I tests, fairness results and model card",
     ["tests/test_all.py", "results/expB_fairness_gaps.csv", "results/expB_fairness_levels.csv", "results/expB_imbalance.csv",
      "models/model_card.json", "models/model_card.md"]),
    ("2", "Venu", "Add project notes and Phase II technical report",
     ["README.md", "PHASE_II.md", "Phase_II_Technical_Report.docx", "Phase_II_Technical_Report.pdf", "code/build_report.py"]),
    ("2", "Arya", "Add admission-time features and model training",
     ["code/postacute/features.py", "code/postacute/run_postacute.py"]),
    ("2", "Arya", "Add trained Phase II model and training results",
     ["models/postacute_model.joblib", "results/postacute/postacute_results.json", "results/postacute_run.log"]),
    ("2", "Arya", "Add requirements and container setup", ["requirements.txt", "Dockerfile"]),
    ("2", "Tanusree", "Add Flask server", ["code/postacute/app.py"]),
    ("2", "Tanusree", "Add web pages for predict, worklist and care steps",
     ["code/postacute/static/index.html", "code/postacute/static/ui.css", "code/postacute/static/app.js", "code/postacute/static/care.js", "code/postacute/static/vendor/"]),
    ("2", "Tanusree", "Add demo guide, sample files and Phase II slides",
     ["DEMO.md", "samples/", ".claude/launch.json", "Phase_II_Final_Presentation_v2.pptx", "Phase_II_Final_Presentation_v2.pdf", "Presentation_Script_Final.md",
      "code/build_deck_final.js", "code/deck_art.py", "deck_assets_pa/", "code/package.json", "code/package-lock.json"]),
    ("2", "Riyaz", "Add system evaluation and its results",
     ["code/postacute/evaluate_system.py", "results/postacute/system_eval.json", "results/postacute/compare.json"]),
    ("2", "Riyaz", "Add New York later-year check",
     ["code/postacute/run_ny.py", "models/ny_model.joblib", "results/postacute/ny_results.json"]),
    ("2", "Rohith", "Add sign-in, roles and shared records", ["code/postacute/accounts.py", "code/postacute/static/auth.js"]),
    ("2", "Rohith", "Add automated tests and demo check",
     ["tests/conftest.py", "tests/test_accounts.py", "tests/test_postacute.py", "code/postacute/demo_check.py"]),
    ("2", "Rohith", "Add security notes, checklist and team documents",
     ["SECURITY.md", "REQUIREMENTS_CHECKLIST.md", "CONTRIBUTION_LOG_TEMPLATE.md", "Group3_Preparation_Guide.pdf", "Group3_Who_Owns_Which_Files.pdf",
      "COMMITS.md", "code/build_guide.py", "code/build_file_map.py"]),
]

# files that stay off GitHub: (pattern, why, who looks after it)
LOCAL = [
    ("data/desk.db", "Private: staff accounts. Never share", "nobody"),
    ("data/secret.key", "Private: sign-in key. Never share", "nobody"),
    ("data/raw/*", "UCI dataset (download it; see DATA.md)", "Venu"),
    ("data/dataset_diabetes*", "UCI dataset, original download", "Venu"),
    ("data/external/*", "New York records", "Riyaz"),
    ("logs/audit.jsonl", "Phase I prediction log", "Venu"),
    ("logs/postacute_audit.jsonl", "Phase II prediction log", "Rohith"),
    ("code/catboost_info/*", "Temporary files from a Phase I experiment", "Venu"),
    ("deck_assets$*", "Stray pictures from Phase I slides", "Venu"),
    ("results/render_pa/*", "Phase II slide and report pictures", "Tanusree"),
    ("results/render*", "Phase I slide pictures", "Venu"),
    ("old_versions/*", "Earlier drafts", "all"),
    ("Phase_II_Final_Presentation.p*", "Older Phase II slides (v2 is current)", "all"),
    ("*.zip", "Zip copies of the project", "all"),
    ("Phase_I_Final_Presentation_5presenters.pptx", "Earlier version of the Phase I slides", "all"),
    ("Presentation_Script_4members.md", "Earlier Phase I script", "all"),
]
SKIP_DIRS = {"__pycache__", ".pytest_cache", "node_modules"}


def all_files():
    out = []
    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        out += [Path(root, f).relative_to(ROOT).as_posix() for f in files if not f.startswith("~$")]
    return sorted(out)


def classify(files):
    """path -> (phase, person) for uploads; returns also the local-only list. Stops if a file has no home."""
    uploads, local, unknown = {}, {}, []
    for f in files:
        hit = next(((ph, who) for ph, who, _, paths in COMMITS if any(f == p or (p.endswith("/") and f.startswith(p)) for p in paths)), None)
        if hit:
            uploads[f] = hit
            continue
        rule = next((r for r in LOCAL if fnmatch.fnmatch(f, r[0])), None)
        if rule:
            local.setdefault(rule, []).append(f)
        else:
            unknown.append(f)
    assert not unknown, f"not assigned: {unknown}"
    return uploads, local


def write_commands():
    text = ["# Upload commands for each member", "",
            "Each person runs **only their own block, on their own computer, signed in to their own GitHub account**. Do not run another person's block.",
            "A commit records who uploaded the files. The messages say \"Add\" on purpose; the code was developed with an AI assistant, and each contribution log should say only what that person really did.", "",
            "## First time, everyone", "",
            "1. One person creates an empty repository on github.com and invites the other four (Settings, Collaborators).",
            "2. Unzip `Group3_Repo.zip` on your computer. Call that folder the project copy.",
            "3. Clone the repository into a new folder and set your own name and email:", "",
            "```powershell", "git clone https://github.com/OWNER/REPO.git group3", "```", "```powershell", "cd group3", "```",
            "```powershell", "git config user.name \"Your Name\"", "```", "```powershell", "git config user.email \"your-github-email\"", "```", "",
            "4. Copy **your own files** from the project copy into the same places in `group3`. Venu goes first, because Venu's first upload contains `.gitignore`.",
            "5. Take turns, in the order below, so uploads do not collide.", ""]
    for name in NAMES:
        text += [f"## {name}: {AREA[name]}", ""]
        for phase, who, message, paths in COMMITS:
            if who != name:
                continue
            pull = [] if paths[0] == ".gitignore" else ["```powershell", "git pull --rebase --autostash", "```"]   # nothing to pull before the very first upload
            text += [f"**Phase {'I' if phase == '1' else 'II'}: {message}**", "", *pull,
                     "```powershell", "git add " + " ".join(paths), "```",
                     "```powershell", f"git commit -m \"{message}\" -m \"Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\"", "```",
                     "```powershell", "git push", "```", ""]
    CMDS.write_text("\n".join(text), encoding="utf-8", newline="\n")


INK, LAV, PALE, LINE = (colors.HexColor(c) for c in ("#2b2b2b", "#5b46b8", "#eee9fd", "#cfc5f2"))
WIDTH = A4[0] - 30 * mm
P = ParagraphStyle("p", parent=getSampleStyleSheet()["Normal"], fontName="Helvetica", fontSize=9.5, leading=13, textColor=INK, spaceAfter=4)
CELL = ParagraphStyle("c", parent=P, fontSize=8, leading=10.5, spaceAfter=0)
HEAD = ParagraphStyle("h", parent=CELL, fontName="Helvetica-Bold")
TITLE = ParagraphStyle("t", parent=P, fontName="Helvetica-Bold", fontSize=19, leading=24, textColor=LAV)
H1 = ParagraphStyle("h1", parent=P, fontName="Helvetica-Bold", fontSize=13.5, leading=18, textColor=LAV, spaceBefore=10, spaceAfter=4)
H2 = ParagraphStyle("h2", parent=P, fontName="Helvetica-Bold", fontSize=10, leading=14, spaceBefore=4, spaceAfter=2)


def table(rows, widths):
    data = [[Paragraph(str(c), HEAD if i == 0 else CELL) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[WIDTH * w for w in widths], repeatRows=1, splitInRow=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), PALE), ("GRID", (0, 0), (-1, -1), 0.5, LINE),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def footer(c, d):
    c.setFont("Helvetica", 8)
    c.setFillColor(colors.grey)
    c.drawString(15 * mm, 9 * mm, "Group 3: files by phase and person")
    c.drawRightString(A4[0] - 15 * mm, 9 * mm, str(d.page))


STAGES = [
    ("14 Nov", "Phase I", "Reproduced the published study; prepared the data; trained and saved the first models"),
    ("14-15 Nov", "Phase I", "Website, scoring service, first tests and improved models"),
    ("18-20 Nov", "Phase I", "Slides and speaking scripts"),
    ("9 Dec", "Phase I, then II", "Time check on Phase I; then Phase II features, model, server and first results"),
    ("10 Dec", "Phase II", "New York check, web pages, evaluation, sign-in, report and documents"),
    ("11 Dec", "Phase II", "Preparation guide, current slides, Save to worklist"),
    ("13 Dec", "Phase II", "Report rewritten; file lists and upload commands")]


def timeline(uploads):
    """Files in the order they were first saved, using the dates the computer recorded."""
    def stamp(t):
        d = datetime.fromtimestamp(t)
        return f"{d.day} {d:%b %H:%M}"

    born = lambda f: getattr((ROOT / f).stat(), "st_birthtime", (ROOT / f).stat().st_ctime)
    files = sorted((f for f in uploads if "/vendor/" not in f and not f.startswith("deck_assets")), key=born)   # downloaded library and slide pictures left out
    rows = [[i, stamp(born(f)), stamp((ROOT / f).stat().st_mtime), f, "I" if uploads[f][0] == "1" else "II", uploads[f][1]] for i, f in enumerate(files, 1)]
    return [CondPageBreak(90 * mm), Paragraph("Order of building, first to last (2026)", H1),
            table([["Date", "Phase", "What was built"], *STAGES], [0.13, 0.17, 0.70]), Spacer(1, 6),
            Paragraph("The dates below are what this computer recorded. \"First saved\" is when the file was created here, so a file that was copied, renamed or remade "
                      "can show a later date than the work in it. They are not commit dates.", P),
            table([["No.", "First saved", "Last changed", "File", "Phase", "Responsible"], *rows], [0.06, 0.13, 0.13, 0.47, 0.07, 0.14])]


def main():
    write_commands()
    OUT.touch()   # so this PDF is counted in its own list
    uploads, local = classify(all_files())
    count = lambda name, ph: sum(1 for p, w in uploads.values() if w == name and p == ph)
    story = [Paragraph("Files by phase and person", TITLE),
             Paragraph("Group 3: Beyond Readmission Risk. Every file in the project is listed once. Libraries in code/node_modules and temporary cache files are left out.", P),
             table([["Member", "Area", "Phase I files", "Phase II files"]] + [[n, AREA[n], count(n, "1"), count(n, "2")] for n in NAMES], [0.15, 0.51, 0.17, 0.17]),
             Spacer(1, 5),
             Paragraph("This shows who <b>looks after and uploads</b> each file, not who typed it. The code was developed with an AI assistant. "
                       "<b>app.py</b> is uploaded once by Tanusree, but Arya explains lines 13-16, 38-66, 187-197 and 266-270, and Riyaz explains lines 133-150 and 273 to the end. "
                       "<b>common.py</b> (uploaded by Arya) and the dataset are used by both phases. The last part of this PDF lists the files in the order they were first saved.", P)]
    for ph, title in (("1", "Phase I: readmission research"), ("2", "Phase II: after-care system")):
        story += [CondPageBreak(60 * mm), Paragraph(title, H1)]
        for name in NAMES:
            rows = [[message, "<br/>".join(f for f in sorted(uploads) if any(f == p or (p.endswith("/") and f.startswith(p)) for p in paths))]
                    for phase, who, message, paths in COMMITS if who == name and phase == ph]
            if rows:
                story += [CondPageBreak(35 * mm), Paragraph(f"{name}: {AREA[name]}", H2), table([["Upload (commit message)", "Files"], *rows], [0.33, 0.67])]
    story += [CondPageBreak(60 * mm), Paragraph("Kept on your computer, not uploaded to GitHub", H1),
              table([["What it is", "Looked after by", "Files"]] +
                    [[why, who, ", ".join(f.rsplit("/", 1)[-1] if "/" in pattern else f for f in local[(pattern, why, who)]) +
                      (f"<br/><i>in {pattern.rsplit('/', 1)[0]}/</i>" if "/" in pattern and "*" in pattern.rsplit("/", 1)[-1] else
                       (f"<br/><i>in {pattern.rsplit('/', 1)[0]}/</i>" if "/" in pattern else ""))]
                     for pattern, why, who in LOCAL if (pattern, why, who) in local], [0.24, 0.13, 0.63])]
    story += timeline(uploads)
    SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=13 * mm, bottomMargin=14 * mm,
                      title="Group 3: files by phase and person").build(story, onFirstPage=footer, onLaterPages=footer)
    print("uploads", len(uploads), "| local only", sum(map(len, local.values())))


if __name__ == "__main__":
    main()

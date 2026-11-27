# Upload commands for each member

Each person runs **only their own block, on their own computer, signed in to their own GitHub account**. Do not run another person's block.
A commit records who uploaded the files. The messages say "Add" on purpose; the code was developed with an AI assistant, and each contribution log should say only what that person really did.

## First time, everyone

1. One person creates an empty repository on github.com and invites the other four (Settings, Collaborators).
2. Unzip `Group3_Repo.zip` on your computer. Call that folder the project copy.
3. Clone the repository into a new folder and set your own name and email:

```powershell
git clone https://github.com/OWNER/REPO.git group3
```
```powershell
cd group3
```
```powershell
git config user.name "Your Name"
```
```powershell
git config user.email "your-github-email"
```

4. Copy **your own files** from the project copy into the same places in `group3`. Venu goes first, because Venu's first upload contains `.gitignore`.
5. Take turns, in the order below, so uploads do not collide.

## Venu: Research and documentation

**Phase I: Add Phase I research notes and published-study reproduction**

```powershell
git add .gitignore code/run_experiments.py results/expA_reproduction.json PHASE_I.md DATA.md
```
```powershell
git commit -m "Add Phase I research notes and published-study reproduction" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

**Phase I: Add Phase I slides and scripts**

```powershell
git pull --rebase --autostash
```
```powershell
git add Phase_I_Final_Presentation.pptx Phase_I_Final_Presentation.pdf Presentation_Script.md code/build_deck.js code/deck_data.py results/deck_data.json deck_assets/
```
```powershell
git commit -m "Add Phase I slides and scripts" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

**Phase II: Add project notes and Phase II technical report**

```powershell
git pull --rebase --autostash
```
```powershell
git add README.md PHASE_II.md Phase_II_Technical_Report.docx Phase_II_Technical_Report.pdf code/build_report.py
```
```powershell
git commit -m "Add project notes and Phase II technical report" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

## Arya: AI model and system architecture

**Phase I: Add Phase I data preparation and models**

```powershell
git pull --rebase --autostash
```
```powershell
git add code/common.py code/train_final.py code/improve.py code/improve_v3.py code/explore_v3.py models/readmission_xgb.joblib models/readmission_v2.joblib models/readmission_v3.joblib results/improvement.json results/improvement_v3.json results/explore_v3.json
```
```powershell
git commit -m "Add Phase I data preparation and models" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

**Phase II: Add admission-time features and model training**

```powershell
git pull --rebase --autostash
```
```powershell
git add code/postacute/features.py code/postacute/run_postacute.py
```
```powershell
git commit -m "Add admission-time features and model training" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

**Phase II: Add trained Phase II model and training results**

```powershell
git pull --rebase --autostash
```
```powershell
git add models/postacute_model.joblib results/postacute/postacute_results.json results/postacute_run.log
```
```powershell
git commit -m "Add trained Phase II model and training results" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

**Phase II: Add requirements and container setup**

```powershell
git pull --rebase --autostash
```
```powershell
git add requirements.txt Dockerfile
```
```powershell
git commit -m "Add requirements and container setup" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

## Tanusree: Website and integration

**Phase I: Add Phase I website and scoring service**

```powershell
git pull --rebase --autostash
```
```powershell
git add code/web/ code/service/__init__.py code/service/scorer.py code/service/clinical.py
```
```powershell
git commit -m "Add Phase I website and scoring service" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

**Phase II: Add Flask server**

```powershell
git pull --rebase --autostash
```
```powershell
git add code/postacute/app.py
```
```powershell
git commit -m "Add Flask server" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

**Phase II: Add web pages for predict, worklist and care steps**

```powershell
git pull --rebase --autostash
```
```powershell
git add code/postacute/static/index.html code/postacute/static/ui.css code/postacute/static/app.js code/postacute/static/care.js code/postacute/static/vendor/
```
```powershell
git commit -m "Add web pages for predict, worklist and care steps" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

**Phase II: Add demo guide, sample files and Phase II slides**

```powershell
git pull --rebase --autostash
```
```powershell
git add DEMO.md samples/ .claude/launch.json Phase_II_Final_Presentation_v2.pptx Phase_II_Final_Presentation_v2.pdf Presentation_Script_Final.md code/build_deck_final.js code/deck_art.py deck_assets_pa/ code/package.json code/package-lock.json
```
```powershell
git commit -m "Add demo guide, sample files and Phase II slides" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

## Riyaz: Evaluation

**Phase I: Add Phase I evaluation and result charts**

```powershell
git pull --rebase --autostash
```
```powershell
git add code/temporal_check.py code/service/localcheck.py results/temporal_check.json results/meta.json results/_xhash.txt results/shap_top15.csv results/shap_top10.png results/recall_by_strategy.png
```
```powershell
git commit -m "Add Phase I evaluation and result charts" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

**Phase II: Add system evaluation and its results**

```powershell
git pull --rebase --autostash
```
```powershell
git add code/postacute/evaluate_system.py results/postacute/system_eval.json results/postacute/compare.json
```
```powershell
git commit -m "Add system evaluation and its results" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

**Phase II: Add New York later-year check**

```powershell
git pull --rebase --autostash
```
```powershell
git add code/postacute/run_ny.py models/ny_model.joblib results/postacute/ny_results.json
```
```powershell
git commit -m "Add New York later-year check" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

## Rohith: Testing and Responsible AI

**Phase I: Add Phase I tests, fairness results and model card**

```powershell
git pull --rebase --autostash
```
```powershell
git add tests/test_all.py results/expB_fairness_gaps.csv results/expB_fairness_levels.csv results/expB_imbalance.csv models/model_card.json models/model_card.md
```
```powershell
git commit -m "Add Phase I tests, fairness results and model card" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

**Phase II: Add sign-in, roles and shared records**

```powershell
git pull --rebase --autostash
```
```powershell
git add code/postacute/accounts.py code/postacute/static/auth.js
```
```powershell
git commit -m "Add sign-in, roles and shared records" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

**Phase II: Add automated tests and demo check**

```powershell
git pull --rebase --autostash
```
```powershell
git add tests/conftest.py tests/test_accounts.py tests/test_postacute.py code/postacute/demo_check.py
```
```powershell
git commit -m "Add automated tests and demo check" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

**Phase II: Add security notes, checklist and team documents**

```powershell
git pull --rebase --autostash
```
```powershell
git add SECURITY.md REQUIREMENTS_CHECKLIST.md CONTRIBUTION_LOG_TEMPLATE.md Group3_Preparation_Guide.pdf Group3_Who_Owns_Which_Files.pdf COMMITS.md code/build_guide.py code/build_file_map.py
```
```powershell
git commit -m "Add security notes, checklist and team documents" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```
```powershell
git push
```

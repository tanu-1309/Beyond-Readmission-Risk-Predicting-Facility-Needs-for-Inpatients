# Phase I final presentation: speaking script (10 minutes, 10 slides)

This is a **final research presentation**, so about 70% of the time goes to implementation and results (slides 4 to 9). Background is one slide and method is one slide. The slides carry no presenter names; the split below is only a suggestion for a team of five (two slides each). Swap it freely, and make sure **each member can explain their own contribution** and answer questions on any slide.

| # | Slide | Time | Suggested presenter |
|---|---|---|---|
| 1 | Title | 0:15 | Gavinnolla Tanusree Reddy |
| 2 | Problem and research gap (brief) | 0:40 | Gavinnolla Tanusree Reddy |
| 3 | Methodology and setup (brief) | 0:50 | Venu Gopal Reddy Jakku |
| 4 | **Reproduction of P1** (demo) | 1:15 | Venu Gopal Reddy Jakku |
| 5 | **Comparative evaluation** | 1:00 | Mohammad Riyaz |
| 6 | **Improvement experiment** | 1:00 | Mohammad Riyaz |
| 7 | **Extension: imbalance strategies** (demo) | 1:15 | Rohith Nelluri |
| 8 | **Extension: subgroup fairness** | 0:55 | Rohith Nelluri |
| 9 | Working system (live demo) | 0:55 | Arya Rajeshkumar Chauhan |
| 10 | Conclusion and Phase II | 0:45 | Arya Rajeshkumar Chauhan |
| | **Total** | **~9:30** | |

## Before you start
```bash
python code/web/server.py          # wait about 30 seconds, then open http://localhost:8501
```
Have a second terminal ready for `python code/run_experiments.py` (about 90 seconds; start it earlier and let it print while you talk).

## 1. Title (0:15)
"We rebuilt a published readmission model, tested how the warning threshold changes who gets flagged, and turned it into a working demo."

## 2. Problem and research gap (0:40): keep it short
- 11 in 100 diabetic stays end in a return within 30 days; the rate triples with 3+ prior stays (8.6% to 26.4%).
- Intended use only: **not validated with clinicians**.
- P1 is our baseline. P2, P3, P5 need MIMIC-IV notes, so they are Phase II.
- **Gap we test:** how do class weighting, SMOTE and the threshold change recall and subgroup errors under a patient-level split?

## 3. Methodology and setup (0:50): keep it short
- 99,343 stays, 69,990 patients, split 70/15/15 **by patient** (zero overlap, tested).
- Four models reproduced; four imbalance strategies; v3 ensemble.
- Changes after instructor feedback: fewer models, no "CMS-faithful" claim, discharge-time information only.

## 4. Reproduction of P1 (1:15) **DEMO**
Run `python code/run_experiments.py`; Experiment A prints first.
- Published XGBoost 0.667; ours 0.680 under their split.
- Their positive-class F1 0.032; ours 0.026: the same "catches almost nobody" problem.
- MLP 0.654 vs 0.579: they gave no architecture, so not like-for-like.
- **Leakage:** 6,798 patients sit on both sides of their split. Splitting by patient lowers XGBoost to 0.670.

## 5. Comparative evaluation (1:00)
- Four models, same conditions: 0.658 to 0.670 with overlapping intervals. We cannot rank them.
- At 0.5 recall is at most 2%: 89% accurate yet it rarely warns.
- Biggest drivers (SHAP): earlier stays, discharge destination, number of diagnoses.
- ROC curves for Phase I and v3 nearly overlap.

## 6. Improvement experiment (1:00)
- Feature sets: adding four **patient-history** features (from earlier stays only) gives +0.004; ratio features give nothing.
- Models: XGBoost, LightGBM and CatBoost each about 0.678 to 0.680; their average 0.680.
- **v3 vs Phase I: +0.010 AUC (95% CI 0.006 to 0.015). Real but small.** PR-AUC and expected follow-up cost do not improve.
- Rejected: target encoding (leaked; AUC 0.56). Say what we tried and dropped.

## 7. Extension: imbalance strategies (1:15) **DEMO**
Show Experiment B output, or open **Live evaluator** and drag the threshold.
- H1 supported: XGBoost recall 2% to 58% (weighting) or 47% (threshold); AUC stays 0.670.
- Price: 27% to 36% of patients flagged, about 1 in 5 flags correct.
- H2 supported: SMOTE leaves XGBoost at 1%.
- **Contribution:** recall is set by the threshold you deploy, not by the algorithm.

## 8. Extension: subgroup fairness (0:55)
- H3 partly supported: with class weighting 45% of patients 70+ are flagged vs 27% of under-50s.
- Base readmission rates by age are similar (10.6% to 12.2%), so the gap comes from the model's inputs.
- Men are missed more than women (FNR 0.45 vs 0.39); race gap for XGBoost within 1 point.
- At 0.5 everything looks fair only because nobody is flagged. "Other/Unknown" race has only 84 readmissions.

## 9. Working system (0:55) **LIVE DEMO**
Open http://localhost:8501: alerts, then click the first patient, then "How accurate is it?" and "Is it fair?".
- Levels meant: 23 in 100 High-risk came back, 12 Medium, 6 Low, vs 11 overall.
- Validated API, drift check, 21 tests.
- **Say clearly:** public 1999 to 2008 data, not real patients. Suggested actions are generic examples; flag rules are ours, not clinical standards.

## 10. Conclusion and Phase II (0:45)
- Reproduced the baseline, found the leakage, showed the threshold finding, improved by +0.010, built a demo.
- Limits: old data, no notes, no CMS-style label, one split, no clinical validation.
- Phase II roadmap, each step following a finding: get MIMIC-IV (ceiling is the data), define the label (feedback), add text (P2/P5 vs P3), validate (threshold decides who is flagged).
- Close: **choose and report the operating point deliberately; AUC alone hides who gets flagged.**

## Likely questions
- **"Why only 0.68?"** Old data with no notes, social information or dates. Tuning, extra features and ensembles each added only thousandths. A stronger model needs richer data.
- **"Why not MIMIC-IV?"** It needs credentialed access from PhysioNet, which we did not have in time. It is the Phase II plan.
- **"Is it safe to use?"** No. It is a research demonstration needing clinical validation, privacy and regulatory review.
- **"How do you know there is no leakage?"** Patient-level split with an assertion and a test; history features use only earlier encounters (tested); thresholds chosen on validation only. The one leakage we found (target encoding) we dropped.
- **"What is the 5:1 cost?"** An assumption that a missed readmission costs five follow-up calls; adjustable in the app; clinicians must set it.
- **"Why did you not reproduce P2 and P5?"** They need discharge notes from MIMIC-IV.

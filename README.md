# Early discharge planning for diabetic inpatients (Phase I and II)

See `PHASE_I.md`, `PHASE_II.md`, `DATA.md` and `REQUIREMENTS_CHECKLIST.md`.

**Question:** on the day a diabetic patient is admitted, can a model tell who will need a nursing facility or rehab instead of going home, and can it do that better than the simple rules planners already use (such as "age 75 or older")?

Data: public UCI "Diabetes 130-US Hospitals" (1999-2008). **Research demonstration, not a clinical tool.**
Baseline: Emi-Johnson & Nkrumah (2025), *Predicting 30-Day Hospital Readmission in Patients With Diabetes Using Machine Learning on Electronic Health Record Data*, Cureus 17(4): e82437. We rebuilt its protocol on its own task (readmission) to check our pipeline, then asked a different, earlier question.

## Run it
```bash
pip install -r requirements.txt
# put diabetic_data.csv in data/raw/   (https://archive.ics.uci.edu/dataset/296)
python code/postacute/run_postacute.py   # experiments + final model -> results/postacute/, models/postacute_model.joblib
python code/postacute/app.py             # web desk -> http://localhost:8502
python -m pytest tests -q                # 46 tests
```
Baseline reproduction (readmission, the published paper's protocol) and the earlier readmission work:
```bash
python code/run_experiments.py   # reproduction, model comparison, imbalance x fairness -> results/
python code/temporal_check.py    # time-ordered validation (readmission model)
python code/web/server.py        # earlier readmission evaluator -> http://localhost:8501
```
Rebuild the deck: `node code/build_deck_final.js` (writes `Phase_II_Final_Presentation.pptx`; speaking script `Presentation_Script_Final.md`, demo steps `DEMO.md`).

## Recent data check (New York, 2021-2023)
Download (public, no account; PowerShell), then train:
```powershell
New-Item -ItemType Directory -Force data/external/ny_sparcs | Out-Null
$cols = "discharge_year,hospital_service_area,age_group,gender,race,ethnicity,type_of_admission,patient_disposition,payment_typology_1,emergency_department_indicator,ccsr_diagnosis_code,length_of_stay"
foreach ($y in @(@(2021,"tg3i-cinn"),@(2022,"5dtw-tffi"),@(2023,"46xm-urtu"))) { curl.exe -s --fail -G "https://health.data.ny.gov/resource/$($y[1]).csv" --data-urlencode "`$select=$cols" --data-urlencode "`$where=ccsr_diagnosis_code in('END002','END003')" --data-urlencode "`$limit=200000" -o "data/external/ny_sparcs/diabetes_$($y[0]).csv" }
python code/postacute/run_ny.py
```
* Adults with diabetes as principal diagnosis (a narrower group than the main study; no patient history). Train 2021, calibrate 2022, test 2023 (n = 37,675).
* ROC-AUC **0.724** (age alone 0.687). Planning for 10% finds 21 of 100 facility patients (age: 17).
* The 1999-2008 model on 2023 patients, shared fields only: ROC-AUC 0.708 (2021 model 0.719); it predicts 22% on average when 19% happened.
* Fairness: finds 75% of facility needs for non-Hispanic patients, 33% for Hispanic patients. Reported, not fixed.

## What is where
| Path | Purpose |
|---|---|
| `code/postacute/features.py` | admission-time features only (a test fails if lab counts, medications, discharge fields or the readmission label enter) |
| `code/postacute/run_postacute.py` | LR / RF / XGBoost, imbalance methods (none, class weights, SMOTE), information ablation, calibration, subgroup audit, SHAP, final model |
| `code/postacute/app.py` + `static/` | Flask app with sign-in: Home, Predict (one patient, Save to worklist), Worklist (ranked, with capacity control), Appointments (practice only), Results (accuracy, fairness, recent data, method), Admin |
| `code/postacute/accounts.py` | staff accounts, roles, lockout, shared plans, bookings and saved patients |
| `code/common.py` | data loading and the patient-level split (shared with the readmission work) |
| `tests/test_accounts.py` | sign-in, security and the shared worklist |
| `tests/test_postacute.py` | feature rule, history features, no patient overlap, endpoints, model beats age-only |
| `code/run_experiments.py` | reproduction of the published baseline on readmission |
| `code/web/`, `code/service/` | the earlier readmission evaluator and production scorer |

## Method
* Target: discharged to a facility (hospital transfer, skilled nursing, intermediate care, rehab, long-term care) vs home / home with health service. Deaths, hospice and left-against-advice are excluded.
* Split: 70/15/15 **by patient**; no patient in two sets (asserted and tested). Resampling and thresholds see training and validation data only.
* Features (76), known at admission: age, sex, race, insurance, admission type and source, admitting specialty, working diagnosis, prior visits, earlier stays of the same patient.

## Results (held-out test patients, n = 14,049; facility rate 22%)
* XGBoost + isotonic calibration: ROC-AUC **0.777** (95% CI 0.768 to 0.788). Age alone: 0.698. Demographics + admission details only: 0.735. LR 0.766, RF 0.777.
* **Versus simple rules:** planning for 30 of 300 admissions, the model finds 28 of every 100 facility patients; ranking by age alone finds 20; random finds 10. Against the rule "age 75 or older" (picks 45%, finds 70 of 100), the model at the same workload finds 78. A real but modest gain.
* Imbalance: doing nothing and calibrating afterwards is best. SMOTE lowers ROC-AUC (0.764 vs 0.778); class weights make probabilities unreliable (Brier 0.193 vs 0.140).
* Fairness: with one cut-off the model finds 72% of facility needs for Caucasian patients but 56% for African American patients. Age drives most of the score. Reported, not mitigated.
* Baseline check (readmission, published protocol): published AUC LR 0.642, RF 0.630, XGBoost 0.667, DNN 0.579; ours 0.667, 0.674, 0.680, 0.654 (not exact matches; checks the pipeline).

## Honest limits
* The planning desk's model uses 1999-2008 data without dates. The temporal test (2021 to 2023) is a separate, simpler New York model.
* The working diagnosis is coded for the whole stay, so the full-feature result is optimistic for the day of admission (0.741 without diagnosis and specialty).
* It cannot see home situation, mobility or family support. It guides who to talk to first; it does not decide.
* Phase II: MIMIC-IV (dates, discharge location, 2008-2022; needs PhysioNet credentialing), temporal validation, fairness mitigation, testing with real planners.
* AI assistance disclosure: the code, analyses and slides were developed with an AI assistant (Claude); the team reviewed the results.

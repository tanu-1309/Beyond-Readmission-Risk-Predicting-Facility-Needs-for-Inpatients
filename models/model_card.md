# Model card: readmission risk (Phase I)
- **Model:** XGBoost, 300 trees, depth 4, lr 0.05, no rebalancing; 207 features; trained on 69,470 encounters (patient-level split, 0 overlap).
- **Operating threshold:** 0.13 (max F1 on validation).
- **Test performance** (n=14,851): ROC-AUC 0.670, PR-AUC 0.241, recall 0.475, precision 0.198, F1 0.279, flagged 26.6%.
- **Subgroup error rates at threshold:**

| attribute | group | n | FNR | FPR | flag rate |
|---|---|---|---|---|---|
| race | AfricanAmerican | 2764 | 0.496 | 0.260 | 0.285 |
| race | Caucasian | 11177 | 0.527 | 0.241 | 0.268 |
| race | Other/Unknown | 910 | 0.595 | 0.166 | 0.188 |
| gender | Female | 7990 | 0.500 | 0.250 | 0.278 |
| gender | Male | 6861 | 0.554 | 0.229 | 0.253 |
| age | 50-69 | 5776 | 0.552 | 0.200 | 0.225 |
| age | 70+ | 6679 | 0.510 | 0.293 | 0.316 |
| age | <50 | 2396 | 0.511 | 0.193 | 0.227 |

**Limitations:** 1999-2008 data; no notes; weak discrimination; fixed hyperparameters; research demonstration, not a clinical tool.

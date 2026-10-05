# Phase I: research and reproduction (30-day readmission)
Baseline: Emi-Johnson & Nkrumah (2025), Cureus 17(4): e82437. Related: Al-Zanbouri, Sharma & Raza (2024), arXiv:2403.19057.

| File | Purpose |
|---|---|
| `code/run_experiments.py` | reproduction, model comparison, imbalance and fairness experiments |
| `code/temporal_check.py` | time-ordered check |
| `code/common.py` | data loading and patient-level split (reused by Phase II) |
| `code/web/`, `code/service/` | readmission evaluator built during Phase I |
| `tests/test_all.py` | tests |

Reproduce (from the project folder): `python code/run_experiments.py`

Published vs ours (ROC-AUC): LR 0.642 / 0.667, RF 0.630 / 0.674, XGBoost 0.667 / 0.680, neural network 0.579 / 0.654.

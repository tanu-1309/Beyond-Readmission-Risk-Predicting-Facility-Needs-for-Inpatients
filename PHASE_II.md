# Phase II: AI system (post-acute facility need at admission)
| File | Purpose |
|---|---|
| `code/postacute/features.py` | admission-time features |
| `code/postacute/run_postacute.py` | training, comparison, calibration, final model |
| `code/postacute/run_ny.py` | 2021-2023 temporal test |
| `code/postacute/evaluate_system.py` | failure cases, robustness, component analysis, cost |
| `code/postacute/app.py`, `static/` | web application |
| `code/postacute/demo_check.py` | end-to-end check (app must be running) |
| `tests/test_postacute.py` | tests |
| `samples/` | sample input and output |
| `Phase_II_Technical_Report.docx/.pdf` | technical report (`python code/build_report.py`) |

Reproduce the main results, from the project folder:
```
pip install -r requirements.txt
python code/postacute/run_postacute.py
python code/postacute/run_ny.py
python code/postacute/evaluate_system.py
python -m pytest tests -q
python code/postacute/app.py
```
No prompts or agent workflows are used: the system does not call a language model.

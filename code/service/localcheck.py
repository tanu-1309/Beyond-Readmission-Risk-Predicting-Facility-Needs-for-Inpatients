"""'Check it on your own data': how does the model behave on a site's recent outcomes, and can it be recalibrated?"""
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.model_selection import cross_val_predict, StratifiedKFold

OUTCOME_COLS = ("readmitted", "returned_30d", "readmitted_30d")


def outcome(df):
    """0/1 outcome from the first recognised column: '<30' = 1, 'NO'/'>30' = 0, or 0/1/True/False/yes/no."""
    for c in OUTCOME_COLS:
        if c in df.columns:
            def one(v):
                s = str(v).strip().lower()
                if s in ("<30", "1", "true", "yes", "y", "1.0"): return 1
                if s in (">30", "no", "n", "0", "false", "0.0"): return 0
                return np.nan
            return c, df[c].map(one).astype(float)
    return None, None


def _logit(p):
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p)).reshape(-1, 1)


def local_check(p, y, thr, groups=None):
    """p: model risks, y: 0/1 outcomes (same length, no NaN)."""
    p, y = np.asarray(p, float), np.asarray(y, int)
    n, pos = len(y), int(y.sum())
    out = dict(n=n, readmitted=pos, observed_rate=float(y.mean()), mean_predicted=float(p.mean()), threshold=float(thr))
    if pos < 10 or n - pos < 10:
        out["too_small"] = True
        out["message"] = f"Only {pos} readmissions among {n} patients. At least 10 readmissions and 10 non-readmissions are needed for a meaningful check; 300+ patients is better."
        return out
    f = p >= thr
    out.update(roc_auc=float(roc_auc_score(y, p)), pr_auc=float(average_precision_score(y, p)), brier=float(brier_score_loss(y, p)),
               flagged=float(f.mean()), recall=float(y[f].sum() / pos), precision=float(y[f].mean()) if f.any() else 0.0)
    # calibration in quintiles of predicted risk
    q = pd.qcut(pd.Series(p).rank(method="first"), 5, labels=False)
    out["calibration"] = [dict(bin=int(b) + 1, predicted=float(p[q == b].mean()), observed=float(y[q == b].mean()), n=int((q == b).sum())) for b in range(5)]
    # recalibration (Platt on log-odds), judged on cross-validated predictions so it is not graded on its own answers
    if n >= 300 and pos >= 30:
        Z = _logit(p)
        cv = cross_val_predict(LogisticRegression(C=1e6), Z, y, cv=StratifiedKFold(5, shuffle=True, random_state=1), method="predict_proba")[:, 1]
        lr = LogisticRegression(C=1e6).fit(Z, y)
        out["recalibration"] = dict(slope=float(lr.coef_[0, 0]), intercept=float(lr.intercept_[0]), brier_before=out["brier"], brier_after_cv=float(brier_score_loss(y, cv)),
                                    mean_after=float(cv.mean()), new_threshold=float(lr.predict_proba(_logit([thr]))[0, 1]))
    gap = out["mean_predicted"] - out["observed_rate"]
    notes = []
    if abs(gap) > 0.02: notes.append(f"Scores run {'high' if gap > 0 else 'low'} here: the model predicts {out['mean_predicted']*100:.1f}% on average, but {out['observed_rate']*100:.1f}% really returned.")
    else: notes.append("Average predicted risk matches what happened here.")
    a = out["roc_auc"]
    notes.append("Ranking quality (ROC-AUC) is %.2f, %s." % (a, "similar to the held-out result (about 0.68)" if a >= 0.65 else "below the held-out result (about 0.68), so treat the list with extra care"))
    if "recalibration" in out and out["recalibration"]["brier_after_cv"] < out["brier"] - 0.0005:
        notes.append("Recalibrating on your data improves the probabilities. Use the adjusted score and cut-off shown below.")
    if n < 1000: notes.append(f"With only {n} patients these numbers are rough (the ranking score can easily be off by 0.05 either way); use 1,000+ if you can.")
    out["message"] = " ".join(notes)
    if groups is not None:
        rows = []
        for name, g in groups.items():
            g = np.asarray(g)
            for lvl in pd.unique(g[~pd.isna(g)]):
                m = g == lvl
                if m.sum() < 50 or y[m].sum() < 5: continue
                rows.append(dict(attribute=name, group=str(lvl), n=int(m.sum()), readmitted=int(y[m].sum()), flagged=float(f[m].mean()), missed=float(1 - y[m & f].sum() / y[m].sum())))
        out["subgroups"] = rows
    return out

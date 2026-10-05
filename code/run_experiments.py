"""Phase I experiments: 30-day readmission, UCI Diabetes 130-US Hospitals (1999-2008).

Reproduces the P1 pipeline (Emi-Johnson & Nkrumah, 2025): LR / RF / XGBoost / MLP + SHAP,
then runs the extension: imbalance handling x subgroup fairness under a patient-level split.
All numbers in the presentation come from results/*.json|csv written here.
"""
import json, time, warnings
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split, GroupShuffleSplit
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (roc_auc_score, average_precision_score, f1_score,
                             recall_score, precision_score, brier_score_loss, confusion_matrix)
from xgboost import XGBClassifier
from imblearn.over_sampling import SMOTE
import shap

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"; RES.mkdir(exist_ok=True)
SEED = 42
rng = np.random.RandomState(SEED)

# ------------------------------------------------------------------ data
df = pd.read_csv(ROOT / "data/raw/diabetic_data.csv", na_values="?")
n_raw = len(df)
# P1 exclusions: died in hospital / discharged to hospice
excl = {11, 13, 14, 19, 20, 21}
df = df[~df.discharge_disposition_id.isin(excl)].copy()
n_after = len(df)
df["y"] = (df.readmitted == "<30").astype(int)

def icd_group(code):
    if pd.isna(code): return "Missing"
    c = str(code)
    if c.startswith("V"): return "Other"
    if c.startswith("E"): return "Other"
    v = float(c)
    if 390 <= v <= 459 or v == 785: return "Circulatory"
    if 460 <= v <= 519 or v == 786: return "Respiratory"
    if 520 <= v <= 579 or v == 787: return "Digestive"
    if int(v) == 250: return "Diabetes"
    if 800 <= v <= 999: return "Injury"
    if 710 <= v <= 739: return "Musculoskeletal"
    if 580 <= v <= 629 or v == 788: return "Genitourinary"
    if 140 <= v <= 239: return "Neoplasms"
    return "Other"

for c in ["diag_1", "diag_2", "diag_3"]:
    df[c] = df[c].map(icd_group)
age_mid = {"[0-10)": 5, "[10-20)": 15, "[20-30)": 25, "[30-40)": 35, "[40-50)": 45,
           "[50-60)": 55, "[60-70)": 65, "[70-80)": 75, "[80-90)": 85, "[90-100)": 95}
df["age_num"] = df.age.map(age_mid)
df["age_group"] = pd.cut(df.age_num, [0, 50, 70, 100], labels=["<50", "50-69", "70+"], right=False)
df["race"] = df.race.fillna("Unknown")
df["race_grp"] = df.race.where(df.race.isin(["Caucasian", "AfricanAmerican"]), "Other/Unknown")
df["medical_specialty"] = df.medical_specialty.fillna("Unknown")
df["payer_code"] = df.payer_code.fillna("Unknown")
# id columns that are really categories
for c in ["admission_type_id", "discharge_disposition_id", "admission_source_id"]:
    df[c] = df[c].astype(str)
# medical specialty: keep top 15, rest -> Other (high cardinality)
top = df.medical_specialty.value_counts().index[:15]
df["medical_specialty"] = df.medical_specialty.where(df.medical_specialty.isin(top), "Other")

meta = df[["patient_nbr", "race_grp", "gender", "age_group", "y"]].copy()
drop = ["encounter_id", "patient_nbr", "weight", "readmitted", "y", "age", "race_grp",
        "age_group", "examide", "citoglipton"]  # last two are constant
X = df.drop(columns=[c for c in drop if c in df.columns])
cat_cols = X.select_dtypes(include=["object", "category"]).columns.tolist()
X = pd.get_dummies(X, columns=cat_cols, dtype=float)
X.columns = [str(c).replace("[", "(").replace("]", ")").replace("<", "lt") for c in X.columns]
y = df.y.values
groups = df.patient_nbr.values
print("rows raw", n_raw, "after excl", n_after, "features", X.shape[1], "prevalence", y.mean())

cohort = dict(raw_encounters=int(n_raw), after_exclusions=int(n_after),
              patients=int(df.patient_nbr.nunique()), n_features=int(X.shape[1]),
              prevalence=float(y.mean()), n_positive=int(y.sum()))

# ------------------------------------------------------------------ splits
def patient_split(idx, groups, frac, seed):
    gss = GroupShuffleSplit(n_splits=1, test_size=frac, random_state=seed)
    a, b = next(gss.split(idx, groups=groups[idx]))
    return idx[a], idx[b]

idx_all = np.arange(len(df))
tv_idx, te_idx = patient_split(idx_all, groups, 0.15, SEED)          # 85 / 15
tr_idx, va_idx = patient_split(tv_idx, groups, 0.15 / 0.85, SEED)    # 70 / 15 / 15
assert not set(groups[tr_idx]) & set(groups[te_idx])
assert not set(groups[tr_idx]) & set(groups[va_idx])
split_info = dict(train=int(len(tr_idx)), val=int(len(va_idx)), test=int(len(te_idx)),
                  test_pos=int(y[te_idx].sum()), test_prev=float(y[te_idx].mean()),
                  patient_overlap_train_test=0)

# ------------------------------------------------------------------ models
spw = (y[tr_idx] == 0).sum() / (y[tr_idx] == 1).sum()

def make(name, weighted=False):
    if name == "LR":
        return LogisticRegression(max_iter=2000, C=1.0, class_weight="balanced" if weighted else None)
    if name == "RF":
        return RandomForestClassifier(n_estimators=300, min_samples_leaf=5, n_jobs=-1, random_state=SEED,
                                      class_weight="balanced_subsample" if weighted else None)
    if name == "XGB":
        return XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8,
                             colsample_bytree=0.8, eval_metric="logloss", n_jobs=-1, random_state=SEED,
                             scale_pos_weight=spw if weighted else 1.0)
    if name == "MLP":
        return MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=60, early_stopping=True, random_state=SEED)

def fit_predict(name, tr, te_list, weighted=False, smote=False):
    Xtr, ytr = X.values[tr], y[tr]
    sc = None
    if name in ("LR", "MLP"):
        sc = StandardScaler().fit(Xtr)
        f = (lambda a: sc.transform(a))
    else:
        f = (lambda a: a)
    if smote:
        Xtr, ytr = SMOTE(random_state=SEED).fit_resample(Xtr, ytr)
    m = make(name, weighted).fit(f(Xtr), ytr)
    return m, [m.predict_proba(f(X.values[t]))[:, 1] for t in te_list]

def boot_ci(yt, p, g, B=200):
    ug = np.unique(g); res = []
    gi = {u: np.where(g == u)[0] for u in ug}
    for _ in range(B):
        s = rng.choice(ug, len(ug), replace=True)
        ii = np.concatenate([gi[u] for u in s])
        if yt[ii].min() == yt[ii].max(): continue
        res.append(roc_auc_score(yt[ii], p[ii]))
    return float(np.percentile(res, 2.5)), float(np.percentile(res, 97.5))

def metrics(yt, p, thr, g=None):
    pred = (p >= thr).astype(int)
    out = dict(roc_auc=roc_auc_score(yt, p), pr_auc=average_precision_score(yt, p),
               brier=brier_score_loss(yt, p), thr=float(thr),
               recall=recall_score(yt, pred), precision=precision_score(yt, pred, zero_division=0),
               f1=f1_score(yt, pred, zero_division=0), acc=float((pred == yt).mean()),
               flagged=float(pred.mean()))
    if g is not None:
        out["auc_ci"] = boot_ci(yt, p, g)
    return out

def best_f1_thr(yv, pv):
    ts = np.linspace(0.02, 0.6, 117)
    return float(ts[np.argmax([f1_score(yv, (pv >= t).astype(int), zero_division=0) for t in ts])])

def fairness(pred, yt, sens):
    rows = {}
    for gname, gv in sens.items():
        for lvl in pd.unique(gv):
            m = gv == lvl
            if m.sum() < 50 or yt[m].sum() < 5: continue
            tn, fp, fn, tp = confusion_matrix(yt[m], pred[m], labels=[0, 1]).ravel()
            rows[(gname, str(lvl))] = dict(n=int(m.sum()), pos=int(yt[m].sum()),
                                           FNR=fn / max(fn + tp, 1), FPR=fp / max(fp + tn, 1),
                                           flag_rate=float(pred[m].mean()))
    return rows

# ================================================================== EXP A: reproduction of P1
t0 = time.time()
yte = y[te_idx]; gte = groups[te_idx]
repro = {}
# (i) encounter-level stratified 80/20 split, as in P1 (patients can leak across split)
e_tr, e_te = train_test_split(idx_all, test_size=0.2, stratify=y, random_state=SEED)
overlap = len(set(groups[e_tr]) & set(groups[e_te]))
# P1 used LR / RF / XGB / DNN with default-0.5 threshold and no resampling
for name in ["LR", "RF", "XGB", "MLP"]:
    _, (p_e,) = fit_predict(name, e_tr, [e_te])
    me = metrics(y[e_te], p_e, 0.5)
    _, (p_p, p_v) = fit_predict(name, tr_idx, [te_idx, va_idx])
    mp = metrics(yte, p_p, 0.5, gte)
    repro[name] = dict(encounter_split=me, patient_split=mp)
    print(name, "enc AUC %.3f | patient AUC %.3f  recall %.3f f1 %.3f" %
          (me["roc_auc"], mp["roc_auc"], mp["recall"], mp["f1"]), flush=True)
repro_meta = dict(patients_in_both_encounter_split=int(overlap),
                  published=dict(LR=None, RF=None, XGB=0.667, MLP=0.579,
                                 XGB_posclass_f1=0.032, test_prev=0.112))
json.dump(dict(repro=repro, meta=repro_meta, cohort=cohort, split=split_info),
          open(RES / "expA_reproduction.json", "w"), indent=1)

# ================================================================== EXP B: imbalance x fairness (extension)
sens = dict(race=meta.race_grp.values[te_idx], gender=meta.gender.values[te_idx],
            age=meta.age_group.astype(str).values[te_idx])
ext = []; fair_rows = []
for name in ["LR", "RF", "XGB"]:
    _, (p0, v0) = fit_predict(name, tr_idx, [te_idx, va_idx])
    thr_tuned = best_f1_thr(y[va_idx], v0)
    configs = {"none": (p0, 0.5)}
    _, (pw,) = fit_predict(name, tr_idx, [te_idx], weighted=True); configs["class_weight"] = (pw, 0.5)
    _, (ps,) = fit_predict(name, tr_idx, [te_idx], smote=True); configs["SMOTE"] = (ps, 0.5)
    configs["threshold"] = (p0, thr_tuned)
    for strat, (p, thr) in configs.items():
        m = metrics(yte, p, thr, gte); m.update(model=name, strategy=strat)
        ext.append(m)
        fr = fairness((p >= thr).astype(int), yte, sens)
        for (gname, lvl), v in fr.items():
            fair_rows.append(dict(model=name, strategy=strat, group=gname, level=lvl, **v))
        print(name, strat, "AUC %.3f PR %.3f rec %.3f prec %.3f F1 %.3f thr %.2f" %
              (m["roc_auc"], m["pr_auc"], m["recall"], m["precision"], m["f1"], thr), flush=True)
ext_df = pd.DataFrame(ext); ext_df["auc_lo"] = ext_df.auc_ci.map(lambda t: t[0]); ext_df["auc_hi"] = ext_df.auc_ci.map(lambda t: t[1])
ext_df.drop(columns="auc_ci").to_csv(RES / "expB_imbalance.csv", index=False)
fdf = pd.DataFrame(fair_rows); fdf.to_csv(RES / "expB_fairness_levels.csv", index=False)

# gap summary: max-min across levels within each sensitive attribute
gap = (fdf.groupby(["model", "strategy", "group"])
          .agg(FNR_gap=("FNR", lambda s: s.max() - s.min()), FPR_gap=("FPR", lambda s: s.max() - s.min()))
          .reset_index())
gap.to_csv(RES / "expB_fairness_gaps.csv", index=False)

# ================================================================== SHAP (XGBoost, class weight off, patient split)
mx, _ = fit_predict("XGB", tr_idx, [te_idx])
samp = rng.choice(te_idx, 3000, replace=False)
sv = shap.TreeExplainer(mx).shap_values(X.iloc[samp])
imp = pd.Series(np.abs(sv).mean(0), index=X.columns).sort_values(ascending=False)
imp.head(15).to_csv(RES / "shap_top15.csv", header=["mean_abs_shap"])
plt.figure(figsize=(6, 4.5))
imp.head(10)[::-1].plot.barh(color="#2A7F8E"); plt.xlabel("mean |SHAP|"); plt.tight_layout()
plt.savefig(RES / "shap_top10.png", dpi=200); plt.close()

# ================================================================== figures
fig, ax = plt.subplots(figsize=(6.2, 3.8))
w = 0.2
for i, s in enumerate(["none", "class_weight", "SMOTE", "threshold"]):
    sub = ext_df[ext_df.strategy == s]
    ax.bar(np.arange(3) + i * w, sub.recall.values, w, label=s,
           color=["#9AA5B1", "#2A7F8E", "#E07A5F", "#3D405B"][i])
ax.set_xticks(np.arange(3) + 1.5 * w); ax.set_xticklabels(["LR", "RF", "XGB"])
ax.set_ylabel("Recall (readmitted class)"); ax.legend(frameon=False, fontsize=8, ncol=2)
for sp in ["top", "right"]: ax.spines[sp].set_visible(False)
plt.tight_layout(); plt.savefig(RES / "recall_by_strategy.png", dpi=200); plt.close()

json.dump(dict(cohort=cohort, split=split_info, seconds=time.time() - t0), open(RES / "meta.json", "w"), indent=1)
print("done", time.time() - t0)

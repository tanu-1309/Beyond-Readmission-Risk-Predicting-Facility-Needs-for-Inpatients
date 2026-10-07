"""Shared data prep + model helpers for the web app (same logic as run_experiments.py)."""
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.model_selection import GroupShuffleSplit
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import confusion_matrix
from xgboost import XGBClassifier
from imblearn.over_sampling import SMOTE

ROOT = Path(__file__).resolve().parent.parent
SEED = 42


def _icd(code):
    if pd.isna(code): return "Missing"
    c = str(code)
    if c[0] in "VE": return "Other"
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


MED_COLS = ["metformin","repaglinide","nateglinide","chlorpropamide","glimepiride","acetohexamide","glipizide","glyburide","tolbutamide",
            "pioglitazone","rosiglitazone","acarbose","miglitol","troglitazone","tolazamide","insulin","glyburide-metformin",
            "glipizide-metformin","glimepiride-pioglitazone","metformin-rosiglitazone","metformin-pioglitazone"]


def featurize(df, top_specialties=None, columns=None):
    """Raw UCI-style encounter rows -> (model matrix X, aux frame with subgroup columns, top_specialties)."""
    df = df.copy()
    for c in ["diag_1", "diag_2", "diag_3"]:
        df[c] = df[c].map(_icd)
    mid = {f"[{a}-{a+10})": a + 5 for a in range(0, 100, 10)}
    df["age_num"] = df.age.map(mid)
    aux = pd.DataFrame(index=df.index)
    aux["age_group"] = pd.cut(df.age_num, [0, 50, 70, 100], labels=["<50", "50-69", "70+"], right=False).astype(str)
    df["race"] = df.race.fillna("Unknown")
    aux["race_grp"] = df.race.where(df.race.isin(["Caucasian", "AfricanAmerican"]), "Other/Unknown")
    aux["gender"] = df.gender
    df["medical_specialty"] = df.medical_specialty.fillna("Unknown")
    df["payer_code"] = df.payer_code.fillna("Unknown")
    for c in ["admission_type_id", "discharge_disposition_id", "admission_source_id"]:
        df[c] = df[c].astype(str)
    if top_specialties is None:
        top_specialties = list(df.medical_specialty.value_counts().index[:15])
    df["medical_specialty"] = df.medical_specialty.where(df.medical_specialty.isin(top_specialties), "Other")
    drop = ["encounter_id", "patient_nbr", "weight", "readmitted", "y", "age", "examide", "citoglipton"]
    X = df.drop(columns=[c for c in drop if c in df.columns])
    cats = X.select_dtypes(include=["object", "category"]).columns.tolist()
    X = pd.get_dummies(X, columns=cats, dtype=float)
    X.columns = [str(c).replace("[", "(").replace("]", ")").replace("<", "lt") for c in X.columns]
    if columns is not None:
        X = X.reindex(columns=columns, fill_value=0.0)
    return X, aux, top_specialties


HIST_COLS = ["prior_enc", "prior_bounce", "prev_was_bounce", "prior_los_sum"]


def history_features(raw):
    """Per-patient history from EARLIER encounters only (ordered by encounter_id): count, earlier 30-day returns, last stay was a bounce-back, total earlier days.
    In production these come from the EHR (admission history), not from labels."""
    g = raw[["patient_nbr", "encounter_id", "time_in_hospital", "readmitted"]].copy()
    g["pos"] = np.arange(len(g)); g["y"] = (g.readmitted == "<30").astype(int)
    g = g.sort_values(["patient_nbr", "encounter_id"])
    grp = g.groupby("patient_nbr")
    g["prior_enc"] = grp.cumcount()
    g["prior_bounce"] = grp.y.cumsum() - g.y
    g["prev_was_bounce"] = grp.y.shift(1).fillna(0)
    g["prior_los_sum"] = grp.time_in_hospital.cumsum() - g.time_in_hospital
    return g.sort_values("pos")[HIST_COLS].reset_index(drop=True).astype(float)


def load():
    raw = pd.read_csv(ROOT / "data/raw/diabetic_data.csv", na_values="?", low_memory=False)
    raw = raw[~raw.discharge_disposition_id.isin({11, 13, 14, 19, 20, 21})].copy().reset_index(drop=True)
    y = (raw.readmitted == "<30").astype(int).values
    X, aux, top = featurize(raw)
    meta = aux.copy(); meta["patient_nbr"] = raw.patient_nbr.values; meta["y"] = y
    groups = raw.patient_nbr.values

    def psplit(idx, frac):
        a, b = next(GroupShuffleSplit(1, test_size=frac, random_state=SEED).split(idx, groups=groups[idx]))
        return idx[a], idx[b]
    allx = np.arange(len(raw))
    tv, te = psplit(allx, 0.15)
    tr, va = psplit(tv, 0.15 / 0.85)
    XH = pd.concat([X, history_features(raw)], axis=1)
    return dict(X=X, XH=XH, y=y, meta=meta.reset_index(drop=True), tr=tr, va=va, te=te, raw=raw, top_specialties=top)


def make(name, weighted, spw):
    if name == "LR": return LogisticRegression(max_iter=2000, class_weight="balanced" if weighted else None)
    if name == "RF": return RandomForestClassifier(n_estimators=300, min_samples_leaf=5, n_jobs=-1, random_state=SEED, class_weight="balanced_subsample" if weighted else None)
    if name == "XGB": return XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", n_jobs=-1, random_state=SEED, scale_pos_weight=spw if weighted else 1.0)
    return MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=60, early_stopping=True, random_state=SEED)


def train_predict(D, name, strategy):
    """strategy: none | class_weight | SMOTE. Returns (model, test probs, val probs)."""
    X, y, tr = D["X"].values, D["y"], D["tr"]
    spw = (y[tr] == 0).sum() / (y[tr] == 1).sum()
    Xtr, ytr = X[tr], y[tr]
    sc = StandardScaler().fit(Xtr) if name in ("LR", "MLP") else None
    f = (lambda a: sc.transform(a)) if sc else (lambda a: a)
    if strategy == "SMOTE":
        Xtr, ytr = SMOTE(random_state=SEED).fit_resample(Xtr, ytr)
    m = make(name, strategy == "class_weight", spw).fit(f(Xtr), ytr)
    return m, m.predict_proba(f(X[D["te"]]))[:, 1], m.predict_proba(f(X[D["va"]]))[:, 1]


def subgroup_table(pred, yt, meta_te):
    rows = []
    for g, col in [("race", "race_grp"), ("gender", "gender"), ("age", "age_group")]:
        for lvl in sorted(meta_te[col].unique()):
            mk = (meta_te[col] == lvl).values
            if mk.sum() < 50 or yt[mk].sum() < 5: continue
            tn, fp, fn, tp = confusion_matrix(yt[mk], pred[mk], labels=[0, 1]).ravel()
            rows.append(dict(attribute=g, group=lvl, n=int(mk.sum()), readmitted=int(yt[mk].sum()),
                             FNR=fn / max(fn + tp, 1), FPR=fp / max(fp + tn, 1), flag_rate=float(pred[mk].mean())))
    return pd.DataFrame(rows)


class Platt:
    """Sigmoid (Platt) calibration on the log-odds of a raw score."""
    @staticmethod
    def _z(p):
        p = np.clip(np.asarray(p), 1e-6, 1 - 1e-6); return np.log(p / (1 - p)).reshape(-1, 1)

    def fit(self, p, y):
        self.m = LogisticRegression(C=1e6).fit(self._z(p), y); return self

    def predict(self, p): return self.m.predict_proba(self._z(p))[:, 1]


class Ident:
    def predict(self, p): return np.asarray(p)

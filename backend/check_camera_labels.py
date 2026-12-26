"""Why can the model not predict the label for new people? Looks at the label table only (10 seconds)."""
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedKFold

from camera_features import to_vector

warnings.filterwarnings("ignore")
df = pd.read_csv("camera_features.csv").dropna(subset=["yaw", "pitch", "gaze", "label"]).reset_index(drop=True)
y = df["label"].astype(int).to_numpy()
groups = df["candidate"].factorize()[0]

print("1) Share of 'confident' (label 1) for each person:")
per = df.groupby("candidate")["label"].agg(["mean", "count"]).round(2)
print(per.T.to_string())
print("   spread between people (std of the shares):", round(float(per["mean"].std()), 2))

print("\n2) Does the label follow the text columns written in the CSV? (share of label 1)")
for col in ["expression", "direction", "eye"]:
    t = df[df[col] != ""].groupby(col)["label"].agg(["mean", "count"]).round(2)
    print(f"   {col}:", {k: (float(r['mean']), int(r['count'])) for k, r in t.iterrows()})


def auc(X, splitter, **kw):
    oof = np.zeros(len(y))
    for tr, te in splitter.split(X, y, **kw):
        oof[te] = RandomForestClassifier(n_estimators=200, min_samples_leaf=3, random_state=0, n_jobs=-1).fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
    return round(float(roc_auc_score(y, oof)), 3)


mids = df.groupby("candidate")["pitch"].transform("median")
X = np.array([to_vector(r, m) for r, m in zip(df.to_dict("records"), mids)])
Xc = pd.get_dummies(df[["expression", "direction", "eye"]]).to_numpy().astype(float)
print("\n3) How well can each be predicted? (AUC, 0.5 = guessing, 1.0 = perfect)")
print("   our camera features, NEW people  :", auc(X, GroupKFold(5), groups=groups))
print("   our camera features, SAME people :", auc(X, StratifiedKFold(5, shuffle=True, random_state=0)))
print("   the CSV text columns, NEW people :", auc(Xc, GroupKFold(5), groups=groups))
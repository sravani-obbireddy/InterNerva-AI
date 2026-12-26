"""Step 2: train Random Forest, XGBoost and SVM on the Mendeley features and compare them.

Candidates are split into groups: a model is always tested on people it has never seen.

Run:  python train_camera_confidence.py
Test: python train_camera_confidence.py --dry-run
"""
import argparse
import json
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from xgboost import XGBClassifier

from camera_features import BLEND, FEATURES, to_vector

warnings.filterwarnings("ignore")


def fake_table():
    rng = np.random.default_rng(0)
    rows = []
    for c in range(21):
        base = rng.normal(0.0, 0.04)
        for i in range(190):
            label = int(rng.random() < 0.6)
            row = {"yaw": 0.5 + base + rng.normal(0, 0.05 + 0.06 * (1 - label)), "pitch": 0.4 + rng.normal(0, 0.04 + 0.04 * (1 - label)),
                   "gaze": 0.5 + rng.normal(0, 0.05 + 0.06 * (1 - label)), "candidate": f"C{c:02d}", "label": label}
            for k in BLEND:
                row[k] = abs(rng.normal(0.2 + 0.1 * label * (k == "smile"), 0.1))
            rows.append(row)
    return pd.DataFrame(rows)


def metrics(y, pred, prob=None):
    out = {"accuracy": round(float(accuracy_score(y, pred)), 3), "precision": round(float(precision_score(y, pred, zero_division=0)), 3),
           "recall": round(float(recall_score(y, pred, zero_division=0)), 3), "F1": round(float(f1_score(y, pred, zero_division=0)), 3)}
    if prob is not None:
        out["AUC"] = round(float(roc_auc_score(y, prob)), 3)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features", default="camera_features.csv")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    df = fake_table() if args.dry_run else pd.read_csv(args.features)
    df = df.dropna(subset=["yaw", "pitch", "gaze", "label"]).reset_index(drop=True)
    mids = df.groupby("candidate")["pitch"].transform("median")
    X = np.array([to_vector(r, m) for r, m in zip(df.to_dict("records"), mids)])
    y = df["label"].astype(int).to_numpy()
    groups = df["candidate"].factorize()[0]
    print(f"{len(df)} frames, {len(set(groups))} candidates, confident share {y.mean():.2f}")

    # baselines
    forward = (np.abs(X[:, 0]) <= 0.12) & (np.abs(X[:, 1]) <= 0.12) & (np.abs(X[:, 2]) <= 0.15)
    table = {"Always say the majority class": metrics(y, np.full(len(y), int(y.mean() >= 0.5))),
             "Current camera rule (looking forward = confident)": metrics(y, forward.astype(int), forward.astype(float))}

    makers = {
        "Random Forest": lambda: RandomForestClassifier(n_estimators=300, min_samples_leaf=3, class_weight="balanced", random_state=0, n_jobs=-1),
        "XGBoost": lambda: XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8, random_state=0, eval_metric="logloss"),
        "SVM": lambda: make_pipeline(StandardScaler(), SVC(C=3, probability=True, class_weight="balanced", random_state=0)),
    }
    folds = min(5, len(set(groups)))
    oof = {n: np.zeros(len(y)) for n in makers}
    for train, test in GroupKFold(n_splits=folds).split(X, y, groups):
        for name, make in makers.items():
            oof[name][test] = make().fit(X[train], y[train]).predict_proba(X[test])[:, 1]
    for name, prob in oof.items():
        table[name] = metrics(y, (prob >= 0.5).astype(int), prob)

    print(f"\nResults on people the model has never seen ({folds}-fold, split by candidate):")
    for name, m in table.items():
        print(f"  {name:52s} {m}")
    best = max(makers, key=lambda n: table[n]["AUC"])
    print("\nBest model:", best)
    final = makers[best]().fit(X, y)
    joblib.dump({"model": final, "features": FEATURES, "name": best, "metrics": table[best]}, "camera_model.joblib")
    json.dump({"frames": int(len(df)), "candidates": int(len(set(groups))), "results": table, "best": best}, open("camera_training_report.json", "w"), indent=2)
    print("Saved: camera_model.joblib, camera_training_report.json")


if __name__ == "__main__":
    main()

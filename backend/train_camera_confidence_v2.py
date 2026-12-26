"""Camera confidence, second try: features relative to each person's own average.

Reads camera_features.csv (no new extraction). Compares 3 feature sets x 4 models on people never seen.

Run:   python train_camera_confidence_v2.py
Test:  python train_camera_confidence_v2.py --dry-run
"""
import argparse
import json
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from xgboost import XGBClassifier

from camera_features import FEATURES, to_vector
from train_camera_confidence import fake_table

warnings.filterwarnings("ignore")

MAKERS = {
    "Random Forest": lambda: RandomForestClassifier(n_estimators=300, min_samples_leaf=5, class_weight="balanced", random_state=0, n_jobs=-1),
    "XGBoost": lambda: XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.05, subsample=0.8, random_state=0, eval_metric="logloss"),
    "SVM": lambda: make_pipeline(StandardScaler(), SVC(C=1, probability=True, class_weight="balanced", random_state=0)),
    "Logistic Regression": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.3, class_weight="balanced", max_iter=2000)),
}


def relative_to_person(X, who):
    """Each column minus that person's own median of the column."""
    frame = pd.DataFrame(X)
    return (frame - frame.groupby(who).transform("median")).to_numpy()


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
    who = df["candidate"].to_numpy()
    groups = pd.Series(who).factorize()[0]
    sets = {"raw": X, "relative to own average": relative_to_person(X, who), "raw + relative": np.hstack([X, relative_to_person(X, who)])}
    print(f"{len(df)} frames, {len(set(groups))} candidates, confident share {y.mean():.2f}")
    print(f"Majority guess accuracy: {max(y.mean(), 1 - y.mean()):.3f}   (AUC 0.5 = guessing)\n")
    folds = min(5, len(set(groups)))
    results, best = {}, None
    for set_name, features in sets.items():
        for model_name, make in MAKERS.items():
            oof = np.zeros(len(y))
            for tr, te in GroupKFold(n_splits=folds).split(features, y, groups):
                oof[te] = make().fit(features[tr], y[tr]).predict_proba(features[te])[:, 1]
            m = {"AUC": round(float(roc_auc_score(y, oof)), 3), "accuracy": round(float(accuracy_score(y, oof >= 0.5)), 3), "F1": round(float(f1_score(y, oof >= 0.5)), 3)}
            results[f"{set_name} | {model_name}"] = m
            print(f"  {set_name:26s} {model_name:20s} {m}")
            if best is None or m["AUC"] > best[0]:
                best = (m["AUC"], set_name, model_name)
    print(f"\nBest: {best[2]} on '{best[1]}' features, AUC {best[0]} on people it has never seen")
    use = sets[best[1]]
    final = MAKERS[best[2]]().fit(use, y)
    joblib.dump({"model": final, "features": FEATURES, "feature_set": best[1], "name": best[2], "auc": best[0]}, "camera_model_v2.joblib")
    json.dump({"results": results, "best": {"features": best[1], "model": best[2], "AUC": best[0]}}, open("camera_training_report_v2.json", "w"), indent=2)
    print("Saved: camera_model_v2.joblib, camera_training_report_v2.json")


if __name__ == "__main__":
    main()

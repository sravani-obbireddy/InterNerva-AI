"""Trains a second answer quality model with extra off-topic examples (score 0) and compares it with the old one.

Saves quality_model_v2.joblib only. The app's quality_model.joblib and relevance_model.joblib are not changed.
"""
import random

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR

from quality_features import FEATURES, build_features, clean
from quality_runtime import analyze_quality
from train_answer_quality import Cached, load_mohler, metrics, real_embedder

GENERIC = [
    "I am a final year student and I like to learn new technologies and work in a team.",
    "Python is a very popular programming language and many companies use it today.",
    "I am not very sure about this but I will try to learn it in the future.",
    "Yesterday I went to the market with my friend and then we watched a movie.",
    "My strengths are that I am confident, hard working and always willing to learn.",
]


def off_topic(df, count):
    """Good answers of OTHER questions, and general talk, attached to a question with score 0."""
    rng = random.Random(0)
    questions = df.drop_duplicates("question")[["question", "instructor_answer"]].to_dict("records")
    good = df[df["score_avg"] >= 4][["question", "student_answer"]].to_dict("records")
    rows = []
    while len(rows) < count:
        q = rng.choice(questions)
        if rng.random() < 0.15:
            answer = rng.choice(GENERIC)
        else:
            other = rng.choice(good)
            if other["question"] == q["question"]:
                continue
            answer = other["student_answer"]
        rows.append({**q, "student_answer": answer, "score_avg": 0.0})
    return pd.DataFrame(rows)


def features(df, embed, rel_model):
    return np.array([build_features(r.question, r.instructor_answer, r.student_answer, embed, rel_model)[0] for r in df.itertuples()])


def make():
    return make_pipeline(StandardScaler(), SVR(C=10))


def main():
    rel_model = joblib.load("relevance_model.joblib")
    old_bundle = joblib.load("quality_model.joblib")
    embed = Cached(real_embedder())
    print("Loading Mohler ...")
    df = load_mohler()
    neg = off_topic(df, len(df) // 4)
    everything = pd.concat([df, neg], ignore_index=True)
    X = features(everything, embed, rel_model)
    y = everything["score_avg"].to_numpy(dtype=float) * 20
    groups = everything["question"].factorize()[0]
    real = np.arange(len(everything)) < len(df)

    pred_old, pred_new = np.zeros(len(y)), np.zeros(len(y))
    for tr, te in GroupKFold(n_splits=5).split(X, y, groups):
        pred_old[te] = make().fit(X[tr][real[tr]], y[tr][real[tr]]).predict(X[te])
        pred_new[te] = make().fit(X[tr], y[tr]).predict(X[te])
    pred_old, pred_new = np.clip(pred_old, 0, 100), np.clip(pred_new, 0, 100)

    print("\n=== Questions not seen during training ===")
    for name, p in (("OLD", pred_old), ("NEW", pred_new)):
        print(name, "real answers:", metrics(y[real], p[real]), "| off-topic average score:", round(float(p[~real].mean()), 1))

    model = make().fit(X, y)
    new_bundle = {"model": model, "features": FEATURES, "name": "SVM (SVR) + off-topic", "metrics": metrics(y[real], pred_new[real])}
    joblib.dump(new_bundle, "quality_model_v2.joblib")

    cases = [
        ("What is a dictionary in Python?", "A dictionary is a built-in data type that stores data as key and value pairs. Keys must be unique and are used to access values quickly.", [
            ("dict GOOD", "A dictionary stores data in key value pairs. Each key is unique and we use it to get the value."),
            ("dict OWN", "It is a collection where every item has a name and something stored under it, so I can look things up fast by that name."),
            ("dict OFF", "Python is the most popular general purpose programming language. It was introduced in 1989 and first published in 1991.")]),
        ("What is inheritance?", "Inheritance lets a class reuse the properties and methods of another class. The child class can add or override behaviour.", [
            ("inh OWN", "A new class can take everything the parent already has and then change or add what it needs."),
            ("inh HALF", "Inheritance is used in object oriented programming with classes."),
            ("inh OFF", "Java is a popular language that runs on many machines and is used by many companies.")]),
    ]
    print("\n=== Our test answers (old -> new) ===")
    for question, reference, answers in cases:
        for label, answer in answers:
            a = analyze_quality(question, clean(reference), answer, embed, rel_model, old_bundle)["answer_score"]
            b = analyze_quality(question, clean(reference), answer, embed, rel_model, new_bundle)["answer_score"]
            print(label, a, "->", b)
    print("\nSaved: quality_model_v2.joblib (app still uses quality_model.joblib)")


if __name__ == "__main__":
    main()

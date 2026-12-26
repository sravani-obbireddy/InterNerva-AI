"""Trains (1) a relevance model on SQuAD and (2) an answer quality model on Mohler ASAG.

Run:   python train_answer_quality.py
Test:  python train_answer_quality.py --dry-run     (tiny fake data, no downloads)
"""
import argparse
import json
import random
import re
import warnings

import joblib
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, mean_absolute_error, mean_squared_error, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from xgboost import XGBRegressor

from quality_features import FEATURES, build_features, clean, cos, relevance_vector

warnings.filterwarnings("ignore")
random.seed(0)
np.random.seed(0)


class Cached:
    def __init__(self, fn):
        self.fn, self.cache = fn, {}

    def __call__(self, texts):
        texts = list(texts)
        missing = [t for t in dict.fromkeys(texts) if t not in self.cache]
        if missing:
            for t, v in zip(missing, self.fn(missing)):
                self.cache[t] = v
        return np.array([self.cache[t] for t in texts])


def real_embedder():
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer("all-MiniLM-L6-v2")
    return lambda texts: model.encode(list(texts), batch_size=64, normalize_embeddings=True, show_progress_bar=False)


def hash_embedder(dim=64):
    def embed(texts):
        out = np.zeros((len(texts), dim))
        for i, t in enumerate(texts):
            for w in re.findall(r"[a-z0-9']+", t.lower()):
                out[i, hash(w) % dim] += 1
        return out / (np.linalg.norm(out, axis=1, keepdims=True) + 1e-9)
    return embed


# ---------- data ----------
def split_sentences(context):
    return [(m.start(), m.end(), m.group().strip()) for m in re.finditer(r"[^.!?]+[.!?]?\s*", context) if m.group().strip()]


def load_squad_pairs(limit):
    from datasets import load_dataset
    try:
        data = load_dataset("rajpurkar/squad", split="validation")
    except Exception:
        data = load_dataset("squad", split="validation")
    rows = [data[i] for i in range(min(limit, len(data)))]
    return squad_pairs(rows)


def squad_pairs(rows):
    pool = []
    for r in rows:
        pool += [s[2] for s in split_sentences(r["context"])]
    pairs = []
    for gid, r in enumerate(rows):
        start = r["answers"]["answer_start"][0]
        sents = split_sentences(r["context"])
        good = [s for s in sents if s[0] <= start < s[1]]
        if not good:
            continue
        pairs.append((gid, r["question"], good[0][2], 1))
        others = [s[2] for s in sents if s[2] != good[0][2]]
        if others:
            pairs.append((gid, r["question"], random.choice(others), 0))
        pairs.append((gid, r["question"], random.choice(pool), 0))
    return pairs


def load_mohler():
    from datasets import load_dataset
    df = load_dataset("nkazi/MohlerASAG", name="raw", split="open_ended").to_pandas()
    df["student_answer"] = df["student_answer"].map(clean)
    return df[df["student_answer"].str.len() > 0].reset_index(drop=True)


def fake_data():
    vocab = [f"w{i}" for i in range(300)]
    rows = []
    for g in range(60):
        words = random.sample(vocab, 40)
        context = " ".join(" ".join(words[i:i + 10]) + "." for i in range(0, 40, 10))
        sent = " ".join(words[10:20]) + "."
        rows.append({"context": context, "question": "what " + " ".join(words[12:16]),
                     "answers": {"text": [words[15]], "answer_start": [context.index(sent) + 3]}})
    qs = []
    for g in range(40):
        ref = random.sample(vocab, 12)
        for _ in range(25):
            f = random.random()
            ans = random.sample(ref, int(12 * f)) + random.sample(vocab, random.randint(0, 6))
            random.shuffle(ans)
            qs.append({"question": "q " + " ".join(ref[:3]), "instructor_answer": " ".join(ref),
                       "student_answer": " ".join(ans) or "none", "score_avg": min(5, max(0, 5 * f + random.gauss(0, 0.4)))})
    return rows, pd.DataFrame(qs)


# ---------- training ----------
def train_relevance(pairs, embed):
    groups = np.array([p[0] for p in pairs])
    texts = [p[1] for p in pairs] + [p[2] for p in pairs]
    embed(texts)
    X = np.array([relevance_vector(embed([p[1]])[0], embed([p[2]])[0]) for p in pairs])
    y = np.array([p[3] for p in pairs])
    test = groups % 5 == 0
    clf = LogisticRegression(max_iter=3000, C=1.0).fit(X[~test], y[~test])
    prob = clf.predict_proba(X[test])[:, 1]
    report = {
        "pairs": int(len(pairs)),
        "model_auc": round(float(roc_auc_score(y[test], prob)), 3),
        "model_accuracy": round(float(accuracy_score(y[test], prob > 0.5)), 3),
        "cosine_only_auc": round(float(roc_auc_score(y[test], X[test][:, 0])), 3),
    }
    return LogisticRegression(max_iter=3000, C=1.0).fit(X, y), report


def metrics(y, p):
    return {"MAE": round(float(mean_absolute_error(y, p)), 2),
            "RMSE": round(float(np.sqrt(mean_squared_error(y, p))), 2),
            "Pearson": round(float(pearsonr(y, p)[0]), 3),
            "Spearman": round(float(spearmanr(y, p)[0]), 3)}


def train_quality(df, embed, rel_model):
    embed(list(df["question"]) + list(df["instructor_answer"].map(clean)) + list(df["student_answer"]))
    X = np.array([build_features(r.question, r.instructor_answer, r.student_answer, embed, rel_model)[0] for r in df.itertuples()])
    y = df["score_avg"].to_numpy() * 20
    groups = df["question"].factorize()[0]
    candidates = {
        "Random Forest": lambda: RandomForestRegressor(n_estimators=300, min_samples_leaf=3, random_state=0, n_jobs=-1),
        "XGBoost": lambda: XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8, random_state=0),
        "SVM (SVR)": lambda: make_pipeline(StandardScaler(), SVR(C=10)),
    }
    oof = {name: np.zeros(len(y)) for name in candidates}
    for tr, te in GroupKFold(n_splits=5).split(X, y, groups):
        for name, make in candidates.items():
            oof[name][te] = make().fit(X[tr], y[tr]).predict(X[te])
    sim_i, cov_i = FEATURES.index("sim_ref"), FEATURES.index("coverage")
    baseline = np.clip(100 * (0.7 * np.maximum(X[:, sim_i], 0) + 0.3 * X[:, cov_i]), 0, 100)
    table = {"Current formula (70% similarity + 30% coverage)": metrics(y, baseline)}
    table.update({name: metrics(y, np.clip(p, 0, 100)) for name, p in oof.items()})
    best = min(candidates, key=lambda n: table[n]["MAE"])
    final = candidates[best]().fit(X, y)
    return final, best, table, int(len(y)), int(len(set(groups)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--squad-limit", type=int, default=3000)
    args = ap.parse_args()
    if args.dry_run:
        rows, df = fake_data()
        pairs = squad_pairs(rows)
        embed = Cached(hash_embedder())
    else:
        print("Loading SQuAD ...")
        pairs = load_squad_pairs(args.squad_limit)
        print("Loading Mohler ...")
        df = load_mohler()
        embed = Cached(real_embedder())
    print(f"Training relevance model on {len(pairs)} SQuAD pairs ...")
    rel_model, rel_report = train_relevance(pairs, embed)
    print("Relevance:", rel_report)
    print(f"Training answer quality model on {len(df)} Mohler answers ...")
    model, best, table, n, q = train_quality(df, embed, rel_model)
    print(f"\nTest results (questions not seen during training), score scale 0-100, {n} answers, {q} questions:")
    for name, m in table.items():
        print(f"  {name:48s} {m}")
    print("\nBest model:", best)
    joblib.dump(rel_model, "relevance_model.joblib")
    joblib.dump({"model": model, "features": FEATURES, "name": best, "metrics": table[best]}, "quality_model.joblib")
    json.dump({"relevance": rel_report, "quality": table, "best": best, "answers": n, "questions": q},
              open("training_report.json", "w"), indent=2)
    print("Saved: relevance_model.joblib, quality_model.joblib, training_report.json")


if __name__ == "__main__":
    main()

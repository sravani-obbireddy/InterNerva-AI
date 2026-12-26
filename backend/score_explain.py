"""Why this score: SHAP (Shapley) values for the answer quality model.

Uses the `shap` library when it is installed. If it is missing or fails, the same exact Shapley
values are calculated by our own code below, so scoring never stops.

Baseline: the features of the sample answer. Each value says how many points a feature added or
removed, compared with the sample answer.
"""
from math import factorial

import numpy as np

from quality_features import FEATURES, build_features

LABELS = {
    "relevance": "Relevance to the question",
    "cos_q": "Link to the question wording",
    "sim_ref": "Closeness to the sample answer",
    "best_sent_sim": "Best matching sentence",
    "coverage": "Key words covered",
    "len_ratio": "Answer length",
    "n_sentences": "Number of sentences",
    "avg_sent_len": "Sentence length",
    "unique_ratio": "Word variety",
}

try:
    import shap
except Exception:  # shap not installed
    shap = None


def _values_with_shap(model, mine, base):
    explainer = shap.KernelExplainer(model.predict, np.array([base]))
    values = explainer.shap_values(np.array([mine]), nsamples=2 ** len(FEATURES), silent=True)
    return np.asarray(values).reshape(-1)


def _values_exact(model, mine, base):
    n = len(FEATURES)
    rows = np.array([[mine[i] if m >> i & 1 else base[i] for i in range(n)] for m in range(1 << n)])
    pred = model.predict(rows)
    weight = [factorial(s) * factorial(n - s - 1) / factorial(n) for s in range(n)]
    return np.array([
        sum(weight[bin(m).count("1")] * (pred[m | 1 << i] - pred[m]) for m in range(1 << n) if not m >> i & 1)
        for i in range(n)
    ])


def explain_score(question, reference, answer, embed, rel_model, bundle):
    try:
        mine, _ = build_features(question, reference, answer, embed, rel_model)
        base, _ = build_features(question, reference, reference, embed, rel_model)
        model = bundle["model"]
        values = None
        if shap is not None:
            try:
                values = _values_with_shap(model, mine, base)
            except Exception as error:
                print("shap library failed, using own Shapley code:", error)
        if values is None:
            values = _values_exact(model, mine, base)
        effects = [{"label": LABELS[name], "points": round(float(v), 1)} for name, v in zip(FEATURES, values)]
        effects.sort(key=lambda e: abs(e["points"]), reverse=True)
        return [e for e in effects if abs(e["points"]) >= 1][:4]
    except Exception as error:  # the explanation must never stop the scoring
        print("Could not explain the score:", error)
        return []

"""Shared features for the answer quality analyzer (used by training and by the backend)."""
import re

import numpy as np

STOP = set("a an the is are was were be been of to in on for and or it that this with as by at from can will would should".split())
FEATURES = ["relevance", "cos_q", "sim_ref", "best_sent_sim", "coverage", "len_ratio", "n_sentences", "avg_sent_len", "unique_ratio"]


def clean(text):
    return re.sub(r"<[^>]+>", " ", text or "").strip()


def words(text):
    return re.findall(r"[a-z0-9']+", text.lower())


def content_words(text):
    return [w for w in words(text) if w not in STOP]


def sentences(text):
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]
    return parts or [text]


def cos(a, b):
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


def relevance_vector(eq, ea):
    return np.concatenate([[cos(eq, ea)], eq * ea])


def relevance_prob(rel_model, eq, ea):
    return float(rel_model.predict_proba(relevance_vector(eq, ea)[None, :])[0, 1])


def build_features(question, reference, answer, embed, rel_model):
    """embed(list_of_text) -> 2D array. Returns (feature list in FEATURES order, feature dict)."""
    answer, reference = clean(answer), clean(reference)
    sents = sentences(answer)
    eq, er, ea = embed([question, reference, answer])
    es = embed(sents)
    ref_c, ans_c = set(content_words(reference)), set(content_words(answer))
    wa, wr = words(answer), words(reference)
    f = {
        "relevance": relevance_prob(rel_model, eq, ea),
        "cos_q": cos(eq, ea),
        "sim_ref": cos(er, ea),
        "best_sent_sim": max(cos(er, e) for e in es),
        "coverage": len(ref_c & ans_c) / len(ref_c) if ref_c else 0.0,
        "len_ratio": min(len(wa) / max(len(wr), 1), 3.0),
        "n_sentences": float(len(sents)),
        "avg_sent_len": len(wa) / len(sents),
        "unique_ratio": len(set(wa)) / max(len(wa), 1),
    }
    return [f[k] for k in FEATURES], f

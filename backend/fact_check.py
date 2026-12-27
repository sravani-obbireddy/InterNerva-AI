"""Flags sentences that contradict the sample answer (NLI model). Used for Technical answers only."""
import numpy as np

from quality_features import clean, sentences, words

try:
    from sentence_transformers import CrossEncoder

    _model = CrossEncoder("cross-encoder/nli-MiniLM2-L6-H768")
    _contra = next(i for i, label in _model.model.config.id2label.items() if label.lower() == "contradiction")
except Exception as error:
    _model = None
    print("Fact check not available:", error)


def apply(quality, reference, answer, embed):
    if _model is None:
        return quality
    ref = sentences(clean(reference))
    ans = [s for s in sentences(clean(answer)) if len(words(s)) >= 4]
    if not ans:
        return quality
    ref_vectors = embed(ref)
    pairs = [(ref[int(np.argmax(ref_vectors @ v))], s) for s, v in zip(ans, embed(ans))]
    probs = _model.predict(pairs, apply_softmax=True)
    wrong = [s for s, p in zip(ans, probs) if p[_contra] > 0.9]
    if wrong:
        quality["answer_score"] = int(round(quality["answer_score"] * (1 - 0.6 * len(wrong) / len(ans))))
        notes = [n for n in quality["content_feedback"] if not n.startswith("You covered")]
        quality["content_feedback"] = [f'This may be wrong, please check: "{s}"' for s in wrong[:3]] + notes
    return quality

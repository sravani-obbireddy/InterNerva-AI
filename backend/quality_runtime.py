"""Answer quality at run time: trained model score + five dimensions + feedback."""
import numpy as np

from quality_features import build_features, words

FILLERS = {"um", "uh", "umm", "uhh", "hmm", "er", "erm", "ah", "oh"}


def clarity_score(answer, f):
    tokens = words(answer)
    score = 100 - max(0.0, f["avg_sent_len"] - 25) * 3 - max(0.0, 0.6 - f["unique_ratio"]) * 100
    if tokens:
        score -= min(30.0, sum(t in FILLERS for t in tokens) / len(tokens) * 300)
    if len(tokens) < 15:
        score -= (15 - len(tokens)) * 4
    return score


def _pct(x):
    return int(round(max(0.0, min(100.0, float(x)))))


def analyze_quality(question, reference, answer, embed, rel_model, bundle):
    row, f = build_features(question, reference, answer, embed, rel_model)
    score = _pct(bundle["model"].predict(np.array([row]))[0])
    clarity = clarity_score(answer, f)
    dimensions = {
        "relevance": _pct(100 * f["relevance"]),
        "key_points": _pct(100 * f["coverage"]),
        "completeness": _pct(50 * f["coverage"] + 50 * min(f["len_ratio"], 1.0)),
        "clarity": _pct(clarity),
        "closeness": _pct(100 * max(f["best_sent_sim"], 0.0)),
    }
    notes = []
    if f["relevance"] < 0.4:
        notes.append("Your answer did not address the question directly. Start with a direct answer.")
    if f["coverage"] < 0.3:
        notes.append("You missed many key points of the expected answer.")
    elif f["coverage"] >= 0.6:
        notes.append("You covered most of the key points.")
    if f["len_ratio"] < 0.5:
        notes.append("Your answer is shorter than expected. Add an explanation or an example.")
    if f["avg_sent_len"] > 30:
        notes.append("Some sentences are very long. Use shorter sentences so each point is clear.")
    if f["unique_ratio"] < 0.55:
        notes.append("You repeated the same words a lot. Try to explain in different words.")
    return {"answer_score": score, "dimensions": dimensions, "content_feedback": notes}


# ---------------------------------------------------------------------------
# HR, Behavioral and Situational answers: meaning based rules (not a trained model)
# ---------------------------------------------------------------------------
from quality_features import cos, sentences  # noqa: E402

ACTION_CUES = ["i ", "i'm", "i've", "decided", "did", "started", "worked", "made", "asked", "told", "created", "fixed", "built", "organised", "organized", "learned", "tried", "planned"]
CONTEXT_CUES = ["when", "once", "during", "project", "team", "college", "last", "deadline", "time", "class"]
RESULT_CUES = ["result", "finally", "achieved", "improved", "completed", "learned", "success", "worked out", "delivered", "so we", "as a result"]
PLAN_CUES = ["would", "first", "then", "inform", "ask", "check", "discuss", "explain", "listen", "tell", "plan", "will"]


def _has(text, cues):
    low = " " + text.lower() + " "
    return any(c in low for c in cues)


def analyze_soft(question, reference, answer, qtype, embed, rel_model):
    answer = answer.strip()
    ans_sents = sentences(answer)
    ref_sents = sentences(reference)
    eq, ea = embed([question, answer])
    ea_s = embed(ans_sents)
    er_s = embed(ref_sents)

    sims = [max(cos(r, a) for a in ea_s) for r in er_s]
    idea_cov = sum(min(1.0, max(0.0, (s - 0.2) / 0.3)) for s in sims) / len(sims)

    cq = cos(eq, ea)
    scaled_q = min(1.0, max(0.0, (cq - 0.1) / 0.35))
    # Open questions such as "Tell me about yourself" have low question-answer similarity, and the
    # SQuAD relevance model is made for factual questions. So relevance here comes from how close
    # the answer is to the sample answer (what is expected for this question), or to the question.
    relevance = max(min(1.0, max(0.0, (max(sims) - 0.15) / 0.35)), scaled_q)

    tokens = words(answer)
    n = len(tokens)
    length_score = min(1.0, n / 40.0)
    if n > 250:
        length_score *= 0.85
    first_person = 1.0 if sum(t == "i" or t.startswith("i'") for t in tokens) >= 2 else 0.0
    if qtype == "Behavioral":
        parts = [_has(answer, CONTEXT_CUES), _has(answer, ACTION_CUES), _has(answer, RESULT_CUES)]
        structure = 0.5 * length_score + 0.5 * (sum(parts) / 3)
    elif qtype == "Situational":
        structure = 0.6 * length_score + 0.4 * (1.0 if _has(answer, PLAN_CUES) else 0.0)
    else:
        structure = 0.7 * length_score + 0.3 * first_person

    f = {"avg_sent_len": n / len(ans_sents), "unique_ratio": len(set(tokens)) / max(n, 1)}
    clarity = max(0.0, min(100.0, clarity_score(answer, f)))

    # Length and clarity only earn marks when the answer is about the question.
    on_topic = min(1.0, max(relevance, idea_cov) * 1.5)
    score = 100 * (0.30 * relevance + 0.35 * idea_cov) + on_topic * (100 * 0.20 * structure + 0.15 * clarity)
    notes = []
    if relevance < 0.35:
        notes.append("Your answer did not address the question directly. Start with a direct answer.")
    if idea_cov < 0.35:
        notes.append("Add more of the main ideas: who you are, your skills or projects, and your goal for this role.")
    elif idea_cov >= 0.7:
        notes.append("You covered the main ideas well.")
    if n < 25:
        notes.append("Your answer was short. Add a reason or a real example.")
    if qtype == "Behavioral":
        if not parts[0]:
            notes.append("Describe the situation first (when, where, which project).")
        if not parts[1]:
            notes.append("Say clearly what you did yourself.")
        if not parts[2]:
            notes.append("End with the result and what you learned.")
    if qtype == "Situational" and not _has(answer, PLAN_CUES):
        notes.append("Explain your plan step by step: what you would do first, then next.")
    dims = {
        "relevance": _pct(100 * relevance),
        "key_points": _pct(100 * idea_cov),
        "completeness": _pct(50 * structure + 50 * idea_cov),
        "clarity": _pct(clarity),
        "closeness": _pct(100 * max(max(sims), 0.0)),
    }
    return {"answer_score": _pct(score), "dimensions": dims, "content_feedback": notes}

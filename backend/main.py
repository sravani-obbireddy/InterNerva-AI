import os
import re
import tempfile

import joblib
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from faster_whisper import WhisperModel
from sentence_transformers import SentenceTransformer, util

from delivery import delivery_scores, load_audio, voice_stats
from camera import analyze_camera
from quality_runtime import analyze_quality, analyze_soft
from score_explain import explain_score

app = FastAPI(title="InterNerva AI")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174"],
    allow_methods=["*"],
    allow_headers=["*"],
)

whisper = WhisperModel("small", device="cpu", compute_type="int8")
embedder = SentenceTransformer("all-MiniLM-L6-v2")

try:
    relevance_model = joblib.load("relevance_model.joblib")
    quality_bundle = joblib.load("quality_model.joblib")
    print("Loaded trained answer quality model:", quality_bundle["name"])
except Exception as error:
    relevance_model = quality_bundle = None
    print("Trained quality model not found, using the simple formula.", error)


def embed_normalized(texts):
    return embedder.encode(list(texts), normalize_embeddings=True, show_progress_bar=False)


@app.get("/")
def health():
    return {"status": "InterNerva backend running", "trained_quality_model": quality_bundle is not None}


@app.post("/analyze")
def analyze(
    audio: UploadFile = File(...),
    reference_answer: str = Form(...),
    keywords: str = Form(""),
    question: str = Form(""),
    qtype: str = Form(""),
    frames: list[UploadFile] = File(default=[]),
):
    suffix = os.path.splitext(audio.filename or "")[1] or ".webm"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(audio.file.read())
        path = tmp.name
    try:
        segments, info = whisper.transcribe(
            path,
            language="en",
            word_timestamps=True,
            initial_prompt="Umm, let me think. Uh, so, hmm, okay. B.Tech, Python, SQL, React, HTML, CSS, machine learning.",
        )
        words = []
        spoken = []
        for segment in segments:
            spoken.append(segment.text.strip())
            for w in segment.words or []:
                words.append((re.sub(r"[^a-z']", "", w.word.lower()), w.start, w.end))
        words = [w for w in words if w[0]]
        stats = voice_stats(load_audio(path))
    finally:
        os.remove(path)

    text = " ".join(spoken).strip()
    if not words:
        return {"transcript": "", "answer_score": 0, "message": "No speech detected"}

    keys = [k.strip().lower() for k in keywords.split(",") if k.strip()]
    found = [k for k in keys if k in text.lower()]
    result = delivery_scores(words, info.duration, stats)

    if qtype == "Technical" and quality_bundle is not None:
        quality = analyze_quality(question, reference_answer, text, embed_normalized, relevance_model, quality_bundle)
        missed = [k for k in keys if k not in found]
        if missed:
            quality["content_feedback"].append("Key words you did not mention: " + ", ".join(missed[:4]) + ".")
        result.update(quality)
        result["score_source"] = "trained model"
        result["explanation"] = explain_score(question, reference_answer, text, embed_normalized, relevance_model, quality_bundle)
    elif qtype in ("HR", "Behavioral", "Situational"):
        quality = analyze_soft(question, reference_answer, text, qtype, embed_normalized, relevance_model)
        result.update(quality)
        result["score_source"] = "meaning based rules"
    else:
        similarity = float(util.cos_sim(embedder.encode(text), embedder.encode(reference_answer)))
        coverage = len(found) / len(keys) if keys else similarity
        result["answer_score"] = round(100 * (0.7 * max(similarity, 0) + 0.3 * max(coverage, 0)))
        result["score_source"] = "similarity formula"

    result.update({
        "transcript": text,
        "keywords_found": found,
        "keywords_missed": [k for k in keys if k not in found],
    })
    try:
        camera = analyze_camera([f.file.read() for f in frames])
    except Exception as error:
        camera = None
        print("Camera analysis failed:", error)
    if camera and camera.get("available"):
        voice_conf = result.get("confidence_score")
        result["camera"] = camera
        if isinstance(voice_conf, (int, float)) and voice_conf > 0:
            result["voice_confidence"] = voice_conf
            result["confidence_score"] = round(0.6 * voice_conf + 0.4 * camera["camera_score"])
        result["feedback"] = list(result.get("feedback", [])) + camera["feedback"]
    return result


# ---- Saved interview sessions (PostgreSQL) ----
from fastapi import Body

import db

try:
    db.init_db()
    print("Database ready")
except Exception as error:
    print("Database not available:", error)


@app.get("/sessions")
def get_sessions():
    return db.list_sessions()


@app.post("/sessions")
def post_session(session: dict = Body(...)):
    db.save_session(session)
    return {"saved": True}


@app.delete("/sessions/{session_id}")
def remove_session(session_id: str):
    db.delete_session(session_id)
    return {"deleted": True}


@app.delete("/sessions")
def remove_all_sessions():
    db.clear_sessions()
    return {"cleared": True}

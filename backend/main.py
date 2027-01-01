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
import fact_check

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
    quality_bundle = joblib.load("quality_model_v2.joblib")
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
        quality = fact_check.apply(quality, reference_answer, text, embed_normalized)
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


# ---- Saved interview sessions (PostgreSQL) and login ----
from fastapi import Body, Depends, Header, HTTPException

import auth
import db

try:
    db.init_db()
    auth.init_auth()
    print("Database ready")
except Exception as error:
    print("Database not available:", error)


def current_user(authorization: str = Header("")):
    token = authorization.removeprefix("Bearer ").strip()
    user = auth.user_for_token(token) if token else None
    if not user:
        raise HTTPException(401, "Please log in.")
    return user


@app.post("/auth/register")
def register(body: dict = Body(...)):
    try:
        result = auth.register(str(body.get("name", "")), str(body.get("email", "")), str(body.get("password", "")))
    except ValueError as error:
        raise HTTPException(400, str(error))
    with db._connect() as conn:
        count = conn.execute("SELECT count(*) FROM users").fetchone()[0]
    if count == 1:
        db.claim_old_sessions(result["user"]["id"])
    return result


@app.post("/auth/login")
def login(body: dict = Body(...)):
    try:
        return auth.login(str(body.get("email", "")), str(body.get("password", "")))
    except ValueError as error:
        raise HTTPException(400, str(error))


@app.post("/auth/logout")
def logout(authorization: str = Header("")):
    auth.logout(authorization.removeprefix("Bearer ").strip())
    return {"logged_out": True}


@app.get("/auth/me")
def me(user: dict = Depends(current_user)):
    return user


@app.get("/sessions")
def get_sessions(user: dict = Depends(current_user)):
    return db.list_sessions(user["id"])


@app.post("/sessions")
def post_session(session: dict = Body(...), user: dict = Depends(current_user)):
    db.save_session(session, user["id"])
    return {"saved": True}


@app.delete("/sessions/{session_id}")
def remove_session(session_id: str, user: dict = Depends(current_user)):
    db.delete_session(session_id, user["id"])
    return {"deleted": True}


@app.delete("/sessions")
def remove_all_sessions(user: dict = Depends(current_user)):
    db.clear_sessions(user["id"])
    return {"cleared": True}

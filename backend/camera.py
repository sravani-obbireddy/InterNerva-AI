"""Camera analysis with MediaPipe: is the person looking at the camera, and how much does the head move.

The camera score is 50% rules (eye contact, head movement; limits chosen by hand) and 50% a trained
model (Logistic Regression on the Mendeley interview frames). If the trained model file is missing or
fails, the rules alone are used. If MediaPipe or its model file is missing, analyze_camera returns None
and the rest of the app works as before.
"""
import os

import numpy as np

MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "face_landmarker.task")
FRAME_SECONDS = 0.5  # the website sends one photo every half second

MODEL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "camera_model_v2.joblib")

_landmarker = None
_load_error = None
_bundle = None
_bundle_tried = False


def _load():
    global _landmarker, _load_error
    if _landmarker is not None or _load_error is not None:
        return _landmarker
    try:
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision

        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError("face_landmarker.task not found in the backend folder")
        options = vision.FaceLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=MODEL_PATH),
            num_faces=1,
            output_face_blendshapes=True,
            running_mode=vision.RunningMode.IMAGE,
        )
        _landmarker = vision.FaceLandmarker.create_from_options(options)
    except Exception as error:
        _load_error = str(error)
        print("Camera analysis not available:", error)
    return _landmarker


def pose_from_landmarks(lm):
    """lm: list of landmarks with .x and .y (MediaPipe face mesh). Returns yaw, pitch, gaze, nose position."""
    def p(i):
        return np.array([lm[i].x, lm[i].y])

    left, right, nose = p(234), p(454), p(1)
    width = right[0] - left[0]
    if width < 1e-3:
        return None
    yaw = (nose[0] - left[0]) / width  # about 0.5 when the face points at the camera
    eye_mid, chin = (p(33) + p(263)) / 2, p(152)
    pitch = (nose[1] - eye_mid[1]) / max(chin[1] - eye_mid[1], 1e-3)
    gaze = None
    if len(lm) >= 478:  # iris points exist
        right_eye = (p(468)[0] - p(33)[0]) / max(p(133)[0] - p(33)[0], 1e-3)
        left_eye = (p(473)[0] - p(362)[0]) / max(p(263)[0] - p(362)[0], 1e-3)
        gaze = (right_eye + left_eye) / 2  # about 0.5 when the eyes look straight
    return {"yaw": float(yaw), "pitch": float(pitch), "gaze": None if gaze is None else float(gaze),
            "x": float(nose[0] / width), "y": float(nose[1] / width)}


def analyze_poses(poses):
    """poses: one entry per photo, a pose dict or None when no face was found."""
    n = len(poses)
    seen = [p for p in poses if p]
    if n < 4 or len(seen) < 3:
        return {"available": False}
    pitch_mid = float(np.median([p["pitch"] for p in seen]))

    def forward(p):
        ok = 0.38 <= p["yaw"] <= 0.62 and abs(p["pitch"] - pitch_mid) <= 0.12
        if p["gaze"] is not None:
            ok = ok and 0.35 <= p["gaze"] <= 0.65
        return ok

    looking = sum(forward(p) for p in seen) / n
    visible = len(seen) / n

    def away(p):
        return abs(p["yaw"] - 0.5) > 0.12 or abs(p["pitch"] - pitch_mid) > 0.12

    movements, was_away = 0, False
    for p in seen:
        now = away(p)
        if now and not was_away:
            movements += 1
        was_away = now

    steps = [abs(a["yaw"] - b["yaw"]) + abs(a["pitch"] - b["pitch"]) + abs(a["x"] - b["x"]) + abs(a["y"] - b["y"])
             for a, b in zip(seen, seen[1:])]
    shake = float(np.mean(steps)) if steps else 0.0
    steady = max(0.0, 1.0 - shake / 0.6)
    level = "steady" if shake < 0.12 else "some movement" if shake < 0.35 else "restless"

    score = round(100 * (0.45 * looking + 0.25 * visible + 0.30 * steady))
    notes = [f"Camera: you looked at the camera {round(100 * looking)}% of the time and your head moved away {movements} time(s)."]
    if visible < 0.8:
        notes.append("Your face was not always visible. Sit in the middle of the frame with good light.")
    if looking < 0.5:
        notes.append("Look at the camera lens more often, not at the keyboard or the side.")
    if level == "restless":
        notes.append("Your head moved a lot. Keep your head steady while you speak.")
    elif looking >= 0.7 and level == "steady":
        notes.append("Good eye contact and a steady head.")
    return {"available": True, "camera_score": int(max(0, min(100, score))), "looking_at_camera": round(100 * looking),
            "face_visible": round(100 * visible), "head_movements": movements, "movement_level": level,
            "frames": n, "feedback": notes}


def confidence_from_rows(rows, bundle):
    """Trained model: share of 'confident' looking frames (0 to 100), or None. Each person is compared with
    their own average in this answer, the same way the model was trained."""
    from camera_features import to_vector

    if len(rows) < 4:
        return None
    pitch_mid = float(np.median([r["pitch"] for r in rows]))
    X = np.array([to_vector(r, pitch_mid) for r in rows])
    relative = X - np.median(X, axis=0)
    mode = bundle.get("feature_set", "raw")
    if mode == "raw":
        features = X
    elif mode == "raw + relative":
        features = np.hstack([X, relative])
    else:
        return None
    return int(round(100 * float(bundle["model"].predict_proba(features)[:, 1].mean())))


def _model_score(rows):
    global _bundle, _bundle_tried
    if not _bundle_tried:
        _bundle_tried = True
        try:
            import joblib

            _bundle = joblib.load(MODEL_FILE)
            print("Loaded trained camera model:", _bundle.get("name"))
        except Exception as error:
            print("Trained camera model not used, rules only:", error)
    if _bundle is None:
        return None
    try:
        return confidence_from_rows(rows, _bundle)
    except Exception as error:
        print("Trained camera model failed, rules only:", error)
        return None


def analyze_camera(jpeg_bytes_list):
    """jpeg_bytes_list: photos sent by the website. Returns the analysis, or None if the camera part is unavailable."""
    if not jpeg_bytes_list:
        return None
    landmarker = _load()
    if landmarker is None:
        return None
    import cv2
    import mediapipe as mp

    from camera_features import frame_features

    poses, rows = [], []
    for raw in jpeg_bytes_list:
        frame = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            poses.append(None)
            continue
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        result = landmarker.detect(image)
        if not result.face_landmarks:
            poses.append(None)
            continue
        landmarks = result.face_landmarks[0]
        poses.append(pose_from_landmarks(landmarks))
        if result.face_blendshapes:
            row = frame_features(landmarks, result.face_blendshapes[0])
            if row:
                rows.append(row)
    analysis = analyze_poses(poses)
    if analysis.get("available"):
        rules_score = analysis["camera_score"]
        analysis["rules_score"] = rules_score
        model_score = _model_score(rows)
        if model_score is not None:
            analysis["model_score"] = model_score
            analysis["camera_score"] = int(round(0.5 * rules_score + 0.5 * model_score))
            analysis["feedback"].append(f"Camera confidence model: {model_score}/100 (from your expression, eyes and head).")
    return analysis

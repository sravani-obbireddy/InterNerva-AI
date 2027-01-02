import csv, glob, os
import cv2
import mediapipe as mp
import numpy as np
from camera import _load, _model_score, analyze_poses, pose_from_landmarks
from camera_features import FEATURES, frame_features, to_vector

FOLDER = r"C:\confidence_data"
landmarker = _load()
if landmarker is None:
    raise SystemExit("MediaPipe not available")

table = []
for path in sorted(glob.glob(os.path.join(FOLDER, "*.mp4"))):
    video = cv2.VideoCapture(path)
    fps = video.get(cv2.CAP_PROP_FPS) or 30
    poses, rows, i, next_time = [], [], 0, 0.0
    while True:
        ok, frame = video.read()
        if not ok:
            break
        if i / fps >= next_time:
            next_time += 0.5
            if os.path.basename(path) in ("P02_Q1.mp4", "P02_Q5.mp4"):
                frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            result = landmarker.detect(image)
            if not result.face_landmarks:
                poses.append(None)
            else:
                lm = result.face_landmarks[0]
                poses.append(pose_from_landmarks(lm))
                if result.face_blendshapes:
                    row = frame_features(lm, result.face_blendshapes[0])
                    if row:
                        rows.append(row)
        i += 1
    video.release()
    info = analyze_poses(poses)
    name = os.path.basename(path)
    if not info.get("available") or len(rows) < 4:
        print(name, "-> face not detected properly")
        continue
    pitch_mid = float(np.median([r["pitch"] for r in rows]))
    X = np.array([to_vector(r, pitch_mid) for r in rows])
    model = _model_score(rows)
    out = {"video": name, "seconds": round(i / fps), "looking": info["looking_at_camera"],
           "visible": info["face_visible"], "movements": info["head_movements"],
           "rules_score": info["camera_score"], "model_score": model}
    for k, mean, std in zip(FEATURES, X.mean(axis=0), X.std(axis=0)):
        out[k + "_mean"] = round(float(mean), 4)
        out[k + "_std"] = round(float(std), 4)
    table.append(out)
    print(name, "| seconds", out["seconds"], "| looking", out["looking"], "| visible", out["visible"],
          "| movements", out["movements"], "| rules", out["rules_score"], "| model", model)

if table:
    with open(os.path.join(FOLDER, "team_features.csv"), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    print("Saved team_features.csv")

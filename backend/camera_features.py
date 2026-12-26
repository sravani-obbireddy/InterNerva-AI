"""Features from one face photo (MediaPipe landmarks + blendshapes). Shared by training and the app."""
import numpy as np

from camera import pose_from_landmarks

BLEND = {
    "smile": ["mouthSmileLeft", "mouthSmileRight"],
    "frown": ["mouthFrownLeft", "mouthFrownRight"],
    "brow_down": ["browDownLeft", "browDownRight"],
    "brow_up": ["browInnerUp", "browOuterUpLeft", "browOuterUpRight"],
    "blink": ["eyeBlinkLeft", "eyeBlinkRight"],
    "squint": ["eyeSquintLeft", "eyeSquintRight"],
    "jaw_open": ["jawOpen"],
    "mouth_press": ["mouthPressLeft", "mouthPressRight"],
    "look_up": ["eyeLookUpLeft", "eyeLookUpRight"],
    "look_down": ["eyeLookDownLeft", "eyeLookDownRight"],
    "look_in": ["eyeLookInLeft", "eyeLookInRight"],
    "look_out": ["eyeLookOutLeft", "eyeLookOutRight"],
}
FEATURES = ["yaw_off", "pitch_rel", "gaze_off"] + list(BLEND)


def frame_features(landmarks, blendshapes):
    """Raw values for one photo, or None if the pose cannot be measured."""
    pose = pose_from_landmarks(landmarks)
    if pose is None:
        return None
    scores = {c.category_name: c.score for c in blendshapes}
    row = {"yaw": pose["yaw"], "pitch": pose["pitch"], "gaze": pose["gaze"] if pose["gaze"] is not None else 0.5}
    for key, names in BLEND.items():
        row[key] = float(np.mean([scores.get(n, 0.0) for n in names]))
    return row


def to_vector(row, pitch_mid):
    """Model input. pitch_mid is the person's own median pitch (so the camera angle does not matter)."""
    return [abs(row["yaw"] - 0.5), row["pitch"] - pitch_mid, abs(row["gaze"] - 0.5)] + [row[k] for k in BLEND]

"""Step 1: turn the Mendeley frames into a feature table (one row per labelled frame).

Run:  python extract_camera_features.py --data C:\\mendeley\\Data
Quick test with a few frames per person:  add --limit 15
"""
import argparse
import glob
import os
import re

import cv2
import mediapipe as mp
import numpy as np
import pandas as pd
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

from camera_features import frame_features


def make_landmarker(model_path):
    options = vision.FaceLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=model_path),
        num_faces=1,
        output_face_blendshapes=True,
        running_mode=vision.RunningMode.IMAGE,
    )
    return vision.FaceLandmarker.create_from_options(options)


def frame_number(name):
    text = str(name)
    m = re.search(r"face(\d+)", text, re.IGNORECASE) or re.search(r"(\d+)\D*$", text)
    return int(m.group(1)) if m else None


def find_column(df, *keys):
    """Column names differ a little between the CSV files, so match them loosely."""
    for column in df.columns:
        low = str(column).lower().replace("_", " ").strip()
        if any(k in low for k in keys):
            return column
    return None


def image_path(data, candidate, number):
    return os.path.join(data, "candidate_frames", candidate, f"frame{number}.jpg")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=r"C:\mendeley\Data")
    ap.add_argument("--model", default="face_landmarker.task")
    ap.add_argument("--out", default="camera_features.csv")
    ap.add_argument("--limit", type=int, default=0, help="use only this many labelled frames per person (for a quick test)")
    args = ap.parse_args()

    landmarker = make_landmarker(args.model)
    rows, totals = [], {"no_label": 0, "no_image": 0, "no_face": 0}
    for csv_path in sorted(glob.glob(os.path.join(args.data, "labeled_dataset", "*.csv"))):
        candidate = os.path.splitext(os.path.basename(csv_path))[0]
        df = pd.read_csv(csv_path)
        df.columns = [str(c).strip() for c in df.columns]
        c_frame, c_label = find_column(df, "frame", "image", "file"), find_column(df, "label")
        c_expr, c_dir, c_eye = find_column(df, "expression"), find_column(df, "direction"), find_column(df, "eye")
        if c_frame is None or c_label is None:
            print(f"{candidate}: SKIPPED, cannot find the Frame and Label columns. Columns are: {list(df.columns)}")
            continue
        before = len(df)
        df = df.dropna(subset=[c_frame, c_label])
        totals["no_label"] += before - len(df)
        if args.limit:
            df = df.head(args.limit)
        used = 0
        for r in df.to_dict("records"):
            number = frame_number(r[c_frame])
            path = image_path(args.data, candidate, number) if number is not None else None
            if not path or not os.path.exists(path):
                totals["no_image"] += 1
                continue
            frame = cv2.imread(path)
            if frame is None:
                totals["no_image"] += 1
                continue
            result = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
            if not result.face_landmarks:
                totals["no_face"] += 1
                continue
            feats = frame_features(result.face_landmarks[0], result.face_blendshapes[0])
            if feats is None:
                totals["no_face"] += 1
                continue
            try:
                label = int(float(r[c_label]))
            except (TypeError, ValueError):
                totals["no_label"] += 1
                continue
            feats.update({"candidate": candidate, "frame": number, "label": label,
                          "expression": str(r.get(c_expr, "")).strip().lower(),
                          "direction": str(r.get(c_dir, "")).strip().lower(),
                          "eye": str(r.get(c_eye, "")).strip().lower()})
            rows.append(feats)
            used += 1
        print(f"{candidate}: {used} usable frames of {len(df)}")

    out = pd.DataFrame(rows)
    out.to_csv(args.out, index=False)
    print("\nSaved", args.out, "with", len(out), "rows. Skipped:", totals)
    if out.empty:
        return
    print("Label balance (1 = confident):", out["label"].value_counts().to_dict())
    # Sanity check that frameN really belongs to cK_faceN: head direction and smiles should match the CSV text labels.
    fwd = out[out["direction"] == "forward"]
    other = out[(out["direction"] != "forward") & (out["direction"] != "")]
    if len(fwd) > 20 and len(other) > 20:
        print("\nMapping check 1: how far the head is turned from the camera (MediaPipe), smaller = more frontal")
        print("   labelled Forward:", round((fwd["yaw"] - 0.5).abs().mean(), 3), "| labelled other directions:", round((other["yaw"] - 0.5).abs().mean(), 3))
        print("   pitch spread  Forward:", round(fwd["pitch"].std(), 3), "| other:", round(other["pitch"].std(), 3))
    happy, sad = out[out["expression"] == "happy"], out[out["expression"].isin(["sad", "neutral"])]
    if len(happy) > 20 and len(sad) > 20:
        print("Mapping check 2: smile score  labelled happy:", round(happy["smile"].mean(), 3), "| labelled sad or neutral:", round(sad["smile"].mean(), 3))


if __name__ == "__main__":
    main()

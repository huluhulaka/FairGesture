from __future__ import annotations

import argparse
import os
import json
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
import pandas as pd
import yaml

import mediapipe as mp


@dataclass
class Inputs:
    input_video: Optional[str]
    input_frames: Optional[str]
    input_image: Optional[str]


def _ensure_one_input(inputs: Inputs) -> str:
    provided = [k for k, v in vars(inputs).items() if v]
    if len(provided) != 1:
        raise ValueError(f"Provide exactly one of --input_video / --input_frames / --input_image. Got: {provided}")
    return provided[0]


def _sorted_frame_paths(frames_dir: str) -> List[str]:
    exts = {".png", ".jpg", ".jpeg", ".bmp"}
    paths = [
        os.path.join(frames_dir, p)
        for p in os.listdir(frames_dir)
        if os.path.splitext(p.lower())[1] in exts
    ]
    if not paths:
        raise ValueError(f"No image frames found in directory: {frames_dir}")
    # Sort lexicographically (works with 0001.png etc.)
    return sorted(paths)


def _load_config(path: str) -> dict:
    with open(path, "r") as f:
        return yaml.safe_load(f)


def _load_meta(meta_path: str, trial_id: str) -> dict:
    df = pd.read_csv(meta_path)
    # trial_id can be int or str; compare as str
    df["trial_id"] = df["trial_id"].astype(str)
    row = df[df["trial_id"] == str(trial_id)]
    if row.empty:
        raise ValueError(f"trial_id={trial_id} not found in meta table: {meta_path}")
    r = row.iloc[0].to_dict()
    # Keep only commonly expected fields if present
    out = {"trial_id": str(trial_id)}
    for k in ["pg", "self_eval", "acc_conf", "self_eval_scaled", "group", "model_name", "gesture_id", "condition", "task"]:
        if k in r and pd.notna(r[k]):
            out[k] = r[k]
    return out


def _annotate_text(img_bgr: np.ndarray, meta: dict) -> np.ndarray:
    # Minimal overlay: top-left text block
    lines = [f"trial_id: {meta.get('trial_id', '')}"]
    for k in ["pg", "self_eval", "acc_conf", "group", "model_name", "gesture_id", "condition", "task"]:
        if k in meta:
            lines.append(f"{k}: {meta[k]}")
    y = 25
    for line in lines:
        cv2.putText(img_bgr, line, (15, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(img_bgr, line, (15, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1, cv2.LINE_AA)
        y += 22
    return img_bgr


def _mp_drawing_specs(cfg: dict):
    mp_drawing = mp.solutions.drawing_utils
    mp_face_mesh = mp.solutions.face_mesh

    # Use MediaPipe defaults (keeps it simple and stable)
    tess_style = mp_drawing.DrawingSpec(thickness=1, circle_radius=1)
    cont_style = mp_drawing.DrawingSpec(thickness=1, circle_radius=1)
    iris_style = mp_drawing.DrawingSpec(thickness=1, circle_radius=1)

    return mp_drawing, mp_face_mesh, tess_style, cont_style, iris_style


def _draw_overlay(img_bgr: np.ndarray, face_landmarks, cfg: dict) -> np.ndarray:
    mp_drawing, mp_face_mesh, tess_style, cont_style, iris_style = _mp_drawing_specs(cfg)

    out = img_bgr.copy()
    draw_mode = cfg.get("draw_mode", "mesh")
    draw_tess = bool(cfg.get("draw_tesselation", True))
    draw_cont = bool(cfg.get("draw_contours", True))
    draw_irises = bool(cfg.get("draw_irises", False))

    if draw_mode in ("mesh", "points"):
        if draw_tess:
            mp_drawing.draw_landmarks(
                image=out,
                landmark_list=face_landmarks,
                connections=mp_face_mesh.FACEMESH_TESSELATION,
                landmark_drawing_spec=None if draw_mode == "mesh" else tess_style,
                connection_drawing_spec=tess_style,
            )
        if draw_cont:
            mp_drawing.draw_landmarks(
                image=out,
                landmark_list=face_landmarks,
                connections=mp_face_mesh.FACEMESH_CONTOURS,
                landmark_drawing_spec=None,
                connection_drawing_spec=cont_style,
            )
        if draw_irises:
            mp_drawing.draw_landmarks(
                image=out,
                landmark_list=face_landmarks,
                connections=mp_face_mesh.FACEMESH_IRISES,
                landmark_drawing_spec=None,
                connection_drawing_spec=iris_style,
            )

    # Optional highlighting of selected keypoints
    if cfg.get("highlight_keypoints", False):
        h, w = out.shape[:2]
        sets: Dict[str, List[int]] = cfg.get("keypoint_sets", {}) or {}
        for _, idxs in sets.items():
            for lm_id in idxs:
                if 0 <= lm_id < len(face_landmarks.landmark):
                    lm = face_landmarks.landmark[lm_id]
                    x, y = int(lm.x * w), int(lm.y * h)
                    cv2.circle(out, (x, y), 3, (0, 255, 255), -1)

    return out


def _landmarks_to_rows(face_landmarks, frame_idx: int) -> List[dict]:
    rows = []
    if face_landmarks is None:
        return rows
    for lm_id, lm in enumerate(face_landmarks.landmark):
        rows.append(
            {
                "frame_idx": frame_idx,
                "lm_id": lm_id,
                "x": float(lm.x),
                "y": float(lm.y),
                "z": float(lm.z),
                "visibility": float(getattr(lm, "visibility", np.nan)),
                "face_detected": True,
            }
        )
    return rows


def _write_landmarks_table(rows: List[dict], out_path: str, fmt: str) -> None:
    df = pd.DataFrame(rows)
    if df.empty:
        # Still write a minimal file to indicate detection failure
        df = pd.DataFrame([{"frame_idx": 0, "lm_id": np.nan, "x": np.nan, "y": np.nan, "z": np.nan,
                            "visibility": np.nan, "face_detected": False}])
    if fmt == "parquet":
        df.to_parquet(out_path, index=False)
    else:
        df.to_csv(out_path, index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input_video", default=None)
    ap.add_argument("--input_frames", default=None)
    ap.add_argument("--input_image", default=None)
    ap.add_argument("--fps", type=float, default=30.0, help="Used when --input_frames is provided.")
    ap.add_argument("--config", required=True)
    ap.add_argument("--outdir", required=True)

    ap.add_argument("--meta", default=None, help="Optional per-trial table (e.g., pg.csv) for annotation.")
    ap.add_argument("--trial_id", default=None, help="Trial id used to fetch annotation from --meta.")
    args = ap.parse_args()

    inputs = Inputs(args.input_video, args.input_frames, args.input_image)
    mode = _ensure_one_input(inputs)

    cfg = _load_config(args.config)
    os.makedirs(args.outdir, exist_ok=True)

    annotate = bool(cfg.get("annotate_from_meta", False)) and (args.meta is not None) and (args.trial_id is not None)
    meta_dict = _load_meta(args.meta, args.trial_id) if annotate else None

    mp_face_mesh = mp.solutions.face_mesh

    max_num_faces = int(cfg.get("max_num_faces", 1))
    refine_landmarks = bool(cfg.get("refine_landmarks", True))
    min_det = float(cfg.get("min_detection_confidence", 0.5))
    min_track = float(cfg.get("min_tracking_confidence", 0.5))

    write_frames = bool(cfg.get("write_overlay_frames", False))
    write_table = bool(cfg.get("write_landmarks_table", True))
    table_fmt = str(cfg.get("landmarks_format", "csv")).lower()
    if table_fmt not in ("csv", "parquet"):
        raise ValueError("landmarks_format must be 'csv' or 'parquet'")

    all_rows: List[dict] = []
    overlay_frames_dir = os.path.join(args.outdir, "overlay_frames")

    with mp_face_mesh.FaceMesh(
        static_image_mode=(mode == "input_image"),
        max_num_faces=max_num_faces,
        refine_landmarks=refine_landmarks,
        min_detection_confidence=min_det,
        min_tracking_confidence=min_track,
    ) as face_mesh:

        if mode == "input_image":
            img_bgr = cv2.imread(args.input_image)
            if img_bgr is None:
                raise ValueError(f"Cannot read image: {args.input_image}")

            img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
            res = face_mesh.process(img_rgb)

            if res.multi_face_landmarks:
                face_lms = res.multi_face_landmarks[0]
                overlay = _draw_overlay(img_bgr, face_lms, cfg)
                all_rows.extend(_landmarks_to_rows(face_lms, frame_idx=0))
            else:
                overlay = img_bgr.copy()
                # record detection failure
                all_rows.append({"frame_idx": 0, "lm_id": np.nan, "x": np.nan, "y": np.nan, "z": np.nan,
                                 "visibility": np.nan, "face_detected": False})

            if meta_dict is not None:
                overlay = _annotate_text(overlay, meta_dict)

            out_img = os.path.join(args.outdir, "overlay.png")
            cv2.imwrite(out_img, overlay)

        else:
            # Prepare frame source
            if mode == "input_video":
                cap = cv2.VideoCapture(args.input_video)
                if not cap.isOpened():
                    raise ValueError(f"Cannot open video: {args.input_video}")
                fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
                w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                read_frame = lambda: cap.read()
                release = cap.release
            else:
                frame_paths = _sorted_frame_paths(args.input_frames)
                fps = float(args.fps)
                first = cv2.imread(frame_paths[0])
                if first is None:
                    raise ValueError(f"Cannot read first frame: {frame_paths[0]}")
                h, w = first.shape[:2]
                idx = {"i": 0}

                def read_frame():
                    i = idx["i"]
                    if i >= len(frame_paths):
                        return False, None
                    img = cv2.imread(frame_paths[i])
                    idx["i"] += 1
                    return (img is not None), img

                def release():
                    return

            # Video writer
            out_video = os.path.join(args.outdir, "overlay.mp4")
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            vw = cv2.VideoWriter(out_video, fourcc, fps, (w, h))

            if write_frames:
                os.makedirs(overlay_frames_dir, exist_ok=True)

            frame_idx = 0
            while True:
                ok, frame_bgr = read_frame()
                if not ok or frame_bgr is None:
                    break

                frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
                res = face_mesh.process(frame_rgb)

                if res.multi_face_landmarks:
                    face_lms = res.multi_face_landmarks[0]
                    overlay = _draw_overlay(frame_bgr, face_lms, cfg)
                    all_rows.extend(_landmarks_to_rows(face_lms, frame_idx=frame_idx))
                else:
                    overlay = frame_bgr.copy()
                    all_rows.append({"frame_idx": frame_idx, "lm_id": np.nan, "x": np.nan, "y": np.nan, "z": np.nan,
                                     "visibility": np.nan, "face_detected": False})

                if meta_dict is not None and frame_idx == 0:
                    # annotate only once to avoid clutter; modify if you want every frame
                    overlay = _annotate_text(overlay, meta_dict)

                vw.write(overlay)

                if write_frames:
                    out_f = os.path.join(overlay_frames_dir, f"{frame_idx:06d}.png")
                    cv2.imwrite(out_f, overlay)

                frame_idx += 1

            vw.release()
            release()

    # Save landmarks table
    if write_table:
        out_table = os.path.join(args.outdir, f"landmarks.{ 'parquet' if table_fmt=='parquet' else 'csv' }")
        _write_landmarks_table(all_rows, out_table, table_fmt)

    # Save run metadata
    meta_out = {
        "mode": mode,
        "input_video": args.input_video,
        "input_frames": args.input_frames,
        "input_image": args.input_image,
        "config": cfg,
        "annotated": bool(meta_dict is not None),
        "trial_meta": meta_dict if meta_dict is not None else None,
        "outputs": os.listdir(args.outdir),
    }
    with open(os.path.join(args.outdir, "run_metadata.json"), "w") as f:
        json.dump(meta_out, f, indent=2)

    print(f"[OK] wrote outputs to {args.outdir}")


if __name__ == "__main__":
    main()

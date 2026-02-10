Asset 3 — MediaPipe Landmark Overlay Renderer
=============================================

Overview
--------
This asset provides a lightweight tool for visualizing motion execution on a
per-trial basis by overlaying face landmarks detected with MediaPipe Face Mesh.
It supports three input modalities: video, sequential image frames, and single
static images.

The asset is intended to support qualitative diagnosis of Perception Gap cases
by producing concrete, inspectable visual evidence of how users’ movements
unfold over time. It does not assume any fixed gesture set, gesture semantics,
or recognition model.


Purpose and Intended Use
-----------------------
The purpose of this asset is to make execution patterns observable when
aggregated metrics (e.g., Perception Gap) indicate potential misalignment
between user intent and system interpretation.

Typical uses include:
- inspecting high-PG or failed trials identified via Asset 1 and Asset 2
- examining motion characteristics such as amplitude, timing, asymmetry,
  or unintended co-activation
- producing reproducible visual evidence for supplementary materials or
  audit documentation

This asset is diagnostic and exploratory in nature. It does not perform
classification, scoring, or automated interpretation.


Input Modalities
----------------
Exactly one of the following input modes must be provided.

1) Video input
   --input_video path/to/video.mp4

2) Sequential image frames
   --input_frames path/to/frames_dir
   --fps <frames_per_second>

   The directory should contain image files (e.g., PNG or JPG) that can be
   ordered lexicographically.

3) Single static image
   --input_image path/to/image.png


Optional Metadata Input
-----------------------
An optional metadata table may be provided to annotate the visualization.

- --meta path/to/pg.csv
- --trial_id <id>

If provided, the tool overlays available fields (e.g., PG, self-evaluation,
confidence) onto the output visualization for contextual reference.


Output
------
Depending on the input modality, the tool produces:

Video / frame-sequence input:
- overlay.mp4
  Video with MediaPipe face landmarks drawn on each frame

- overlay_frames/ (optional)
  Individual frames with landmark overlays

- landmarks.csv or landmarks.parquet (optional)
  Per-frame landmark coordinates for reproducibility and downstream analysis

Single image input:
- overlay.png
  Image with landmark overlay

- landmarks.csv (optional)
  Landmark coordinates for the single frame

A run_metadata.json file records input parameters and output files.


Landmark Representation
-----------------------
Landmarks are detected using MediaPipe Face Mesh (468 points per face).
Coordinates are stored in normalized image space (x, y, z), as provided by
MediaPipe.

If no face is detected in a frame, this is recorded explicitly in the landmark
table to distinguish detection failure from lack of movement.


Configuration
-------------
Rendering and detection parameters are specified via a YAML configuration file,
for example:

configs/mesh_overlay_default.yaml

Configurable options include:
- MediaPipe detection and tracking thresholds
- rendering mode (mesh, contours, or points)
- highlighting of selected landmark subsets
- whether to export landmark tables or per-frame images

No gesture-specific assumptions are encoded in the configuration.


Example Usage
-------------

Video input:
python scripts/render_mesh_overlay.py \
  --input_video data/example/trial_1042.mp4 \
  --config configs/mesh_overlay_default.yaml \
  --outdir outputs/mesh_overlay/trial_1042/

Frame sequence input:
python scripts/render_mesh_overlay.py \
  --input_frames data/example/frames_1042/ \
  --fps 30 \
  --config configs/mesh_overlay_default.yaml \
  --outdir outputs/mesh_overlay/trial_1042/

Single image input:
python scripts/render_mesh_overlay.py \
  --input_image data/example/frame.png \
  --config configs/mesh_overlay_default.yaml \
  --outdir outputs/mesh_overlay/image_case/


Dependencies
------------
This asset requires Python 3.9 or later and the following packages:
- mediapipe
- opencv-python
- numpy
- pyyaml
- pandas

They can be installed via:
pip install -r requirements_asset3.txt


Scope and Limitations
--------------------
- This asset provides visualization only.
- It does not infer gesture intent or correctness.
- Landmark detection quality depends on input video quality, lighting, and
  face visibility.
- Privacy considerations apply when sharing videos containing identifiable
  faces; users are responsible for anonymization where required.


Role in the Audit Pipeline
--------------------------
This asset is intended to be used after identifying cases of interest via
aggregated Perception Gap analysis (Asset 1) and heatmap-based triage (Asset 2).

Together, the three assets support a workflow from quantitative discrepancy
identification to qualitative, case-level diagnosis.

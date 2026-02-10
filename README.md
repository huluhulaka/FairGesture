# FairGesture — Actionable Auditing Assets

This repository contains the actionable auditing assets accompanying the
paper *Beyond Accuracy: Auditing Allocative Harms in Facial-Gesture Recognition for People with Motor Impairments*

**DOI:** https://doi.org/10.1145/3772318.3791927

The assets support systematic diagnosis of perception–recognition mismatch in
gesture-based interaction systems, with a particular focus on accessibility and
motor-impaired users. All assets are **gesture-agnostic** and can be applied to
different gesture sets, recognition models, and application domains.

---

## Asset Overview

| Asset | Location | Description |
|------|----------|-------------|
| Asset 1 | `1_Perception_Gap/` | Compute Perception Gap (PG) from user self-evaluation and model recognition confidence |
| Asset 2 | `2_Heatmap/` | Visualize group- and category-level PG disparities via heatmaps |
| Asset 3 | `3_Trajectory/` | Inspect execution trajectories using MediaPipe landmark overlays |
| Asset 4 | `4_Checklist.txt` | Interpretive checklist for diagnosing PG mechanisms |

Each asset is designed to be usable independently. Together, they form a
complete auditing pipeline from quantitative discrepancy identification to
qualitative diagnosis.

---

## Recommended Workflow

A typical auditing workflow proceeds as follows:

1. Compute Perception Gap using **Asset 1**
2. Identify disparity patterns using **Asset 2**
3. Inspect representative trials using **Asset 3**
4. Interpret mismatch mechanisms using **Asset 4**

This staged workflow supports progressive reasoning from aggregate metrics to
case-level evidence and structured interpretation.

---

## Scope and Use

These assets are intended for auditing and diagnostic purposes. They do not
assume any fixed gesture taxonomy, interaction technique, or recognition model,
and they do not prescribe design fixes. Instead, they aim to make discrepancies
between user perception and system interpretation observable, interpretable,
and reviewable.

Detailed usage instructions and assumptions for each asset are provided in the
corresponding subdirectory or document.

---

## Availability and Maintenance

The repository is openly available and maintained as a living resource. The
contents may evolve over time to improve documentation, robustness, or
applicability, while remaining aligned with the concepts and analyses reported
in the accompanying paper.

---

## License

This repository is released under the MIT License.

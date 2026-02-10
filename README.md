# FairGesture

This repository contains the actionable auditing assets accompanying the
FairGesture paper, as described in Section 4.4 (Actionable Auditing Assets).

The assets support systematic diagnosis of perception–recognition mismatch
in gesture-based interaction systems, particularly for users with motor
impairments. All assets are gesture-agnostic and can be applied to different
gesture sets, models, and application domains.

---

## Asset Overview

| Asset | Location | Description |
|------|----------|-------------|
| Asset 1 | `1_Perception_Gap/` | Compute Perception Gap (PG) from user self-evaluation and model confidence |
| Asset 2 | `2_Heatmap/` | Visualize group- and category-level PG disparities via heatmaps |
| Asset 3 | `3_Trajectory/` | Inspect execution trajectories using MediaPipe landmark overlays |
| Asset 4 | `4_Checklist.txt` | Interpretive checklist for diagnosing PG mechanisms |

---

## Recommended Workflow

1. Compute Perception Gap using Asset 1  
2. Identify disparity patterns using Asset 2  
3. Inspect representative trials using Asset 3  
4. Interpret mismatch mechanisms using Asset 4  

Each asset is designed to be usable independently, but together they form a
complete auditing pipeline from quantitative discrepancy identification to
qualitative diagnosis.

---

## Documentation

Detailed usage instructions are provided in the README file within each asset
folder, or in the corresponding text document.

---

## License

This repository is released under the MIT License.

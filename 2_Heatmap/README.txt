Asset 2 — Heatmap Visualization for Disparity Inspection
========================================================

Overview
--------
This asset provides a minimal heatmap visualization tool for inspecting
group- and category-level disparities using aggregated Perception Gap (PG)
metrics. It is designed to support auditing and triage beyond raw accuracy by
highlighting systematic misalignment between users’ perceived success and
model interpretation.

The tool is gesture-agnostic: the heatmap rows may correspond to gestures,
commands, classes, or any user-defined labels, and are not restricted to any
specific gesture set or taxonomy.


Primary Metric
--------------
The default and primary metric visualized in this asset is:

- pg_mean: the mean Perception Gap per row–column cell

This choice aligns with the paper’s core analysis, where PG is treated as a
continuous measure of intent–recognition misalignment. Other PG-derived
metrics (e.g., pg_pos_rate) can be visualized by changing the value column.


Input Data Format
-----------------
The script expects a tidy summary table (CSV), typically produced by Asset 1,
containing aggregated PG statistics.

Required Columns
----------------
- A row key column (e.g., gesture_id)
- A column key column (e.g., group)
- A value column (default: pg_mean)

The specific column names are provided as command-line arguments, allowing
reuse across different datasets and label sets.

Optional Columns
----------------
- n_trials:
  If present, this column can be used to mask low-sample cells.
- condition, task, model_name, etc.:
  These may be used to generate separate heatmaps or facets by running the
  script multiple times with different filters.

No assumption is made about the semantics of the row or column labels.


Output Files
------------
The script generates the following outputs:

- heatmap_pg_mean.pdf
  Vector-format heatmap suitable for inclusion in papers or appendices.

- heatmap_pg_mean.png
  Raster preview for quick inspection.

- heatmap_pg_mean_matrix.csv
  The pivoted matrix used to generate the heatmap, saved for traceability
  and reproducibility.

- heatmap_pg_mean_config.json
  A snapshot of plotting parameters (row key, column key, value, filters).


Configuration
-------------
Heatmap parameters may be specified via command-line flags or a configuration
file. Common options include:

- row key (e.g., gesture_id)
- column key (e.g., group)
- value column (default: pg_mean)
- minimum cell size (to mask low-sample entries)
- annotation of cell values

This design allows the same script to be reused for different auditing views
without code modification.


Usage
-----
Typical usage with PG outputs from Asset 1:

python scripts/plot_heatmap.py \
  --input outputs/pg/pg_by_gesture.csv \
  --rows gesture_id \
  --cols group \
  --value pg_mean \
  --out outputs/heatmaps/heatmap_pg_mean.pdf

The script automatically adjusts figure size based on the matrix dimensions.


Dependencies
------------
This asset requires Python 3.9 or later and the following packages:

- pandas
- matplotlib

They can be installed via:

pip install -r requirements.txt



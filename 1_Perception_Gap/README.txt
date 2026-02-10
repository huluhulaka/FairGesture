Asset 1 — Perception Gap Computation 
===============================================================

Overview
--------
This asset provides a script to compute Perception Gap (PG)
on a per-trial basis. PG quantifies the discrepancy between a user’s subjective
assessment of successful action execution and the system’s recognition confidence.

The asset is gesture-agnostic: it does not assume any specific gesture set,
gesture taxonomy, or interaction modality. It can be applied to any system that
produces per-trial recognition confidence and collects user self-evaluation.


Definition of Perception Gap
----------------------------
For each trial i, Perception Gap is computed as:

PG_i = (SelfEval_i - s_min) / (s_max - s_min) - Conf_i

where:
- SelfEval is the user’s self-evaluation score (e.g., 1–8 Likert),
- s_min and s_max define the bounds of the self-evaluation scale,
- Conf is the model’s recognition confidence for the intended action,
  bounded in [0,1].

A positive PG indicates that the user perceived the action as successful while
the system assigned low confidence. A negative PG indicates higher system
confidence than user self-assessment.


Input Data Format
-----------------

Required Input
--------------
The script expects a single CSV file containing one row per trial with the
following required columns:

- trial_id   : string or integer
               Identifier for a single action attempt (used for alignment only)
- self_eval  : numeric
               User self-evaluation score
- acc_conf   : float
               Model confidence for the intended action, in [0,1]

No assumption is made about gesture type, gesture vocabulary, or model
architecture.

Optional Columns
----------------
The following columns are optional. If present, the script automatically
generates additional aggregated outputs.

- gesture_id      : enables aggregation by gesture
- participant_id  : enables aggregation by participant
- group           : enables group-level comparison
- model_name      : enables multi-model comparison
- condition, task, etc. : passed through without assumptions

If optional columns are not provided, the script still produces valid
per-trial PG output.


Output Files
------------

Required Output
---------------
- pg.csv

This file contains one row per trial with the following columns:
- trial_id
- self_eval
- acc_conf
- self_eval_scaled
- pg

Optional Outputs
----------------
The following files are generated only if the corresponding columns exist
in the input data:

- pg_by_gesture.csv
  Aggregated PG statistics per gesture (requires gesture_id)

- pg_by_participant.csv
  Aggregated PG statistics per participant (requires participant_id)

A metadata file (pg_run_metadata.json) records configuration and row counts
for reproducibility.


Configuration
-------------
The self-evaluation scale is configurable via the file:

configs/pg.yaml

Example:
self_eval_min: 1
self_eval_max: 8
strict: true
drop_na: true

This allows reuse of the script with different self-evaluation instruments
(e.g., 1–5 Likert scales or continuous sliders) without code modification.


Usage
-----
Run the script from the repository root:

python scripts/compute_pg.py \
  --input path/to/events.csv \
  --config configs/pg.yaml \
  --outdir outputs/pg/

The script requires only the following Python dependencies:
- pandas
- pyyaml


Notes on acc_conf
-----------------
- acc_conf should represent the model’s confidence assigned to the intended
  action for each trial.
- If a model outputs a probability distribution, acc_conf should correspond
  to the probability of the intended class.
- If only binary correctness is available, acc_conf may be set to 1 for correct
  trials and 0 for incorrect trials. In this case, PG becomes a coarse indicator
  and should be interpreted accordingly.


Scope and Limitations
---------------------
- This asset computes Perception Gap only.
- It does not perform statistical testing, visualization, or trajectory analysis.
- Gesture semantics, gesture similarity, and motor execution characteristics
  are intentionally outside the scope of this script.
- Aggregated outputs are provided as convenience summaries and are not required
  for computing PG.


Intended Use
------------
This asset is designed to support:
- auditing recognition systems beyond raw accuracy,
- comparing subjective and system-level interpretations of action success,
- downstream analyses such as gesture-level disparity inspection or qualitative
  failure diagnosis.

The implementation is intentionally minimal to facilitate reuse across
different gesture sets, models, and application domains.

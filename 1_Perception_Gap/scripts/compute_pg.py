from __future__ import annotations
import argparse
import os
import json
from datetime import datetime
import pandas as pd
import yaml

REQUIRED = ["trial_id", "self_eval", "acc_conf"]

def validate_min(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}. Required={REQUIRED}")

    df = df.copy()
    df["self_eval"] = pd.to_numeric(df["self_eval"], errors="coerce")
    df["acc_conf"] = pd.to_numeric(df["acc_conf"], errors="coerce")

    if cfg.get("drop_na", True):
        df = df.dropna(subset=["self_eval", "acc_conf"])

    lo, hi = cfg["self_eval_min"], cfg["self_eval_max"]
    strict = cfg.get("strict", True)

    bad_self = ~df["self_eval"].between(lo, hi)
    if bad_self.any():
        msg = f"{bad_self.sum()} rows have self_eval outside [{lo},{hi}]."
        if strict:
            raise ValueError(msg)
        df = df[~bad_self]

    bad_conf = ~df["acc_conf"].between(0.0, 1.0)
    if bad_conf.any():
        msg = f"{bad_conf.sum()} rows have acc_conf outside [0,1]."
        if strict:
            raise ValueError(msg)
        df = df[~bad_conf]

    return df

def compute_pg(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    lo, hi = cfg["self_eval_min"], cfg["self_eval_max"]
    df = df.copy()
    df["self_eval_scaled"] = (df["self_eval"] - lo) / (hi - lo)
    df["pg"] = df["self_eval_scaled"] - df["acc_conf"]
    return df

def maybe_group_summary(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    # Only compute if all keys exist
    if not all(k in df.columns for k in keys):
        return pd.DataFrame()
    g = df.groupby(keys, dropna=False)["pg"].agg(
        n_trials="count",
        pg_mean="mean",
        pg_sd="std",
        pg_median="median",
        pg_pos_rate=lambda x: (x > 0).mean(),
        mean_self_eval_scaled=lambda x: df.loc[x.index, "self_eval_scaled"].mean(),
        mean_acc_conf=lambda x: df.loc[x.index, "acc_conf"].mean(),
    ).reset_index()
    g["pg_sd"] = g["pg_sd"].fillna(0.0)
    return g

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="CSV containing trial_id,self_eval,acc_conf (others optional).")
    ap.add_argument("--config", required=True)
    ap.add_argument("--outdir", required=True)
    args = ap.parse_args()

    with open(args.config, "r") as f:
        cfg = yaml.safe_load(f)

    os.makedirs(args.outdir, exist_ok=True)

    df = pd.read_csv(args.input)
    df = validate_min(df, cfg)
    df_pg = compute_pg(df, cfg)

    # Required output
    out_pg = os.path.join(args.outdir, "pg.csv")
    df_pg.to_csv(out_pg, index=False)

    # Optional summaries (only if columns exist)
    # Gesture-level
    by_gesture = maybe_group_summary(df_pg, keys=[k for k in ["gesture_id", "group", "model_name"] if k in df_pg.columns])
    # If user has gesture_id but not others, fall back
    if by_gesture.empty and "gesture_id" in df_pg.columns:
        by_gesture = maybe_group_summary(df_pg, keys=["gesture_id"])
    if not by_gesture.empty:
        by_gesture.to_csv(os.path.join(args.outdir, "pg_by_gesture.csv"), index=False)

    # Participant-level
    by_participant = maybe_group_summary(df_pg, keys=[k for k in ["participant_id", "group", "model_name"] if k in df_pg.columns])
    if by_participant.empty and "participant_id" in df_pg.columns:
        by_participant = maybe_group_summary(df_pg, keys=["participant_id"])
    if not by_participant.empty:
        by_participant.to_csv(os.path.join(args.outdir, "pg_by_participant.csv"), index=False)

    # Metadata snapshot
    meta = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "input": args.input,
        "config": cfg,
        "n_rows_out": int(len(df_pg)),
        "outputs": [os.path.basename(out_pg)] + [
            f for f in ["pg_by_gesture.csv", "pg_by_participant.csv"]
            if os.path.exists(os.path.join(args.outdir, f))
        ],
    }
    with open(os.path.join(args.outdir, "pg_run_metadata.json"), "w") as f:
        json.dump(meta, f, indent=2)

    print(f"[OK] wrote {meta['outputs']} to {args.outdir}")

if __name__ == "__main__":
    main()

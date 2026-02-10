from __future__ import annotations
import argparse, os, json
import pandas as pd
import matplotlib.pyplot as plt

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--rows", required=True, help="Row key column, e.g., gesture_id")
    ap.add_argument("--cols", required=True, help="Column key column, e.g., group")
    ap.add_argument("--value", required=True, help="Value column, e.g., pg_mean")
    ap.add_argument("--n_col", default="n_trials", help="Cell count column name if present")
    ap.add_argument("--min_cell_n", type=int, default=0, help="Mask cells with n < min_cell_n")
    ap.add_argument("--annotate", action="store_true")
    ap.add_argument("--annotate_fmt", default=".2f")
    ap.add_argument("--out", required=True, help="Output path (.pdf or .png)")
    ap.add_argument("--out_matrix_csv", default=None)
    args = ap.parse_args()

    os.makedirs(os.path.dirname(args.out), exist_ok=True)

    df = pd.read_csv(args.input)

    # Basic checks
    for c in [args.rows, args.cols, args.value]:
        if c not in df.columns:
            raise ValueError(f"Missing column '{c}' in input: {args.input}")

    # Pivot to matrix
    mat = df.pivot_table(index=args.rows, columns=args.cols, values=args.value, aggfunc="mean")

    # Optional masking by n_trials (if available)
    mask = None
    if args.min_cell_n and args.n_col in df.columns:
        nmat = df.pivot_table(index=args.rows, columns=args.cols, values=args.n_col, aggfunc="mean")
        mask = nmat < args.min_cell_n
        mat = mat.mask(mask)

    # Save matrix for traceability
    out_matrix = args.out_matrix_csv
    if out_matrix is None:
        out_matrix = os.path.splitext(args.out)[0] + "_matrix.csv"
    mat.to_csv(out_matrix)

    # Plot
    fig_w = max(6, 0.35 * mat.shape[1] + 2)
    fig_h = max(4, 0.25 * mat.shape[0] + 2)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))

    im = ax.imshow(mat.values, aspect="auto")

    ax.set_xticks(range(mat.shape[1]))
    ax.set_xticklabels([str(c) for c in mat.columns], rotation=45, ha="right")
    ax.set_yticks(range(mat.shape[0]))
    ax.set_yticklabels([str(r) for r in mat.index])

    ax.set_xlabel(args.cols)
    ax.set_ylabel(args.rows)
    ax.set_title(f"Heatmap: {args.value}")

    plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    if args.annotate:
        for i in range(mat.shape[0]):
            for j in range(mat.shape[1]):
                v = mat.values[i, j]
                if pd.notna(v):
                    ax.text(j, i, format(v, args.annotate_fmt), ha="center", va="center", fontsize=7)

    plt.tight_layout()
    fig.savefig(args.out, dpi=300)
    plt.close(fig)

    # Save config snapshot
    meta = {
        "input": args.input,
        "rows": args.rows,
        "cols": args.cols,
        "value": args.value,
        "min_cell_n": args.min_cell_n,
        "matrix_csv": out_matrix,
        "output": args.out,
    }
    meta_path = os.path.splitext(args.out)[0] + "_config.json"
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)

    print(f"[OK] wrote {args.out} and {out_matrix}")

if __name__ == "__main__":
    main()

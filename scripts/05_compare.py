#!/usr/bin/env python3
"""Accuracy analysis: C library (float32) vs NeuroKit2 (float64).

Outputs:
  results/tables/table2_accuracy.csv / .md   - 10 metrics x 7 statistics
  results/figures/fig3_bland_altman.{png,pdf} - 2-panel: (a) SDNN, (b) LF/HF
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import pearsonr

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
FIG = os.path.join(RES, "figures")
TAB = os.path.join(RES, "tables")
os.makedirs(FIG, exist_ok=True)
os.makedirs(TAB, exist_ok=True)

# Okabe-Ito colorblind-safe hues; shape is a second encoding.
STYLE = {
    "Fantasia": {"color": "#0072B2", "marker": "o"},
    "MIT-BIH NSR": {"color": "#D55E00", "marker": "^"},
}

plt.rcParams.update({
    "font.size": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#DDDDDD",
    "grid.linewidth": 0.5,
    "axes.axisbelow": True,
    "figure.dpi": 110,
})


def load_merged():
    gt_td = pd.read_csv(os.path.join(RES, "gt_td.csv"))
    c_td = pd.read_csv(os.path.join(RES, "c_td.csv"))
    c_td = c_td.rename(columns={"pnn50": "pnn50", "sdnni": "sdnni"})
    td = gt_td.merge(c_td, on="record", suffixes=("_gt", "_c"))

    gt_fd = pd.read_csv(os.path.join(RES, "gt_fd.csv"))
    c_fd = pd.read_csv(os.path.join(RES, "c_fd.csv"))
    for df in (gt_fd, c_fd):
        df["win_key"] = df["win_start"].round(3)
    fd = gt_fd.merge(c_fd, on=["record", "win_key"], suffixes=("_gt", "_c"))
    assert len(fd) == len(gt_fd) == len(c_fd), (len(fd), len(gt_fd), len(c_fd))
    return td, fd


def stats_row(name, unit, ref, test):
    m = np.isfinite(ref) & np.isfinite(test)
    ref, test = np.asarray(ref)[m], np.asarray(test)[m]
    diff = test - ref
    r = pearsonr(ref, test)[0]
    mae = np.mean(np.abs(diff))
    mape = 100.0 * np.mean(np.abs(diff) / np.abs(ref))
    bias = np.mean(diff)
    sd = np.std(diff, ddof=1)
    # Lin's concordance correlation coefficient (population moments, Lin 1989)
    mx, my = ref.mean(), test.mean()
    sxy = ((ref - mx) * (test - my)).mean()
    ccc = 2.0 * sxy / (ref.var() + test.var() + (mx - my) ** 2)
    return {
        "metric": name,
        "unit": unit,
        "n": int(m.sum()),
        "pearson_r": r,
        "CCC": ccc,
        "MAE": mae,
        "MAPE_pct": mape,
        "bias": bias,
        "LoA_low": bias - 1.96 * sd,
        "LoA_high": bias + 1.96 * sd,
    }


def database_of(rec: str) -> str:
    return "Fantasia" if rec.startswith("fantasia") else "MIT-BIH NSR"


def ba_panel(ax, ref, test, dbs, metric_label, unit,
             point_alpha=0.85, point_size=22, bias_va="bottom"):
    m = np.isfinite(ref) & np.isfinite(test)
    ref, test, dbs = np.asarray(ref)[m], np.asarray(test)[m], np.asarray(dbs)[m]
    mean = (ref + test) / 2.0
    diff = test - ref
    bias = diff.mean()
    sd = diff.std(ddof=1)
    lo, hi = bias - 1.96 * sd, bias + 1.96 * sd

    for db, st in STYLE.items():
        sel = dbs == db
        if not sel.any():
            continue
        ax.scatter(mean[sel], diff[sel], s=point_size, alpha=point_alpha,
                   color=st["color"], marker=st["marker"], linewidths=0,
                   label=f"{db} (n={int(sel.sum())})")

    ax.axhline(bias, color="#333333", lw=1.2)
    ax.axhline(lo, color="#333333", lw=0.9, ls=(0, (5, 3)))
    ax.axhline(hi, color="#333333", lw=0.9, ls=(0, (5, 3)))
    for yv, lbl, va in ((hi, f"+1.96 SD {hi:+.3g}", "bottom"),
                        (bias, f"bias {bias:+.3g}", bias_va),
                        (lo, f"−1.96 SD {lo:+.3g}", "top")):
        ax.annotate(lbl, xy=(1.0, yv), xycoords=("axes fraction", "data"),
                    xytext=(-3, 2 if va == "bottom" else -2),
                    textcoords="offset points", fontsize=6.5, color="#333333",
                    ha="right", va=va)
    ax.set_xlabel(f"Mean of library and NeuroKit2 {metric_label} ({unit})"
                  if unit else f"Mean of library and NeuroKit2 {metric_label}")
    ax.set_ylabel(f"Difference ({unit})" if unit else "Difference")
    ax.legend(frameon=False, fontsize=6.5, loc="best", handletextpad=0.1)
    print(f"  {metric_label}: bias={bias:+.4g}, LoA=[{lo:+.4g}, {hi:+.4g}]")


def main():
    td, fd = load_merged()

    rows = [
        stats_row("MeanNN", "ms", td["mean_nn_gt"], td["mean_nn_c"]),
        stats_row("SDNN", "ms", td["sdnn_gt"], td["sdnn_c"]),
        stats_row("RMSSD", "ms", td["rmssd_gt"], td["rmssd_c"]),
        stats_row("pNN50", "%", td["pnn50_gt"], td["pnn50_c"]),
        stats_row("SDANN", "ms", td["sdann_gt"], td["sdann_c"]),
        stats_row("SDNN index", "ms", td["sdnni_gt"], td["sdnni_c"]),
        stats_row("VLF power", "ms^2", fd["vlf_gt"], fd["vlf_c"]),
        stats_row("LF power", "ms^2", fd["lf_gt"], fd["lf_c"]),
        stats_row("HF power", "ms^2", fd["hf_gt"], fd["hf_c"]),
        stats_row("LF/HF", "-", fd["lfhf_gt"], fd["lfhf_c"]),
    ]
    tab = pd.DataFrame(rows)
    tab.to_csv(os.path.join(TAB, "table2_accuracy.csv"), index=False,
               float_format="%.6g")

    with open(os.path.join(TAB, "table2_accuracy.md"), "w") as f:
        f.write("# Table 2 — Accuracy vs NeuroKit2\n\n")
        f.write("| Metric | Unit | n | Pearson r | CCC | MAE | MAPE (%) | "
                "Bias | 95% LoA |\n|---|---|---|---|---|---|---|---|---|\n")
        for _, r in tab.iterrows():
            f.write(f"| {r['metric']} | {r['unit']} | {r['n']} | "
                    f"{r['pearson_r']:.6f} | {r['CCC']:.6f} | {r['MAE']:.4g} | "
                    f"{r['MAPE_pct']:.4g} | {r['bias']:+.4g} | "
                    f"[{r['LoA_low']:+.4g}, {r['LoA_high']:+.4g}] |\n")
    print(tab.to_string(index=False,
                        float_format=lambda v: f"{v:.6g}"))

    td_db = td["record"].map(database_of)
    fd_db = fd["record"].map(database_of)
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.9),
                             constrained_layout=True)
    ba_panel(axes[0], td["sdnn_gt"], td["sdnn_c"], td_db, "SDNN", "ms",
             bias_va="top")
    ba_panel(axes[1], fd["lfhf_gt"], fd["lfhf_c"], fd_db, "LF/HF ratio", "",
             point_alpha=0.45, point_size=10)
    for ax, tag in zip(axes, "ab"):
        ax.set_title(f"({tag})", loc="left", fontsize=10,
                     fontweight="bold", pad=6)
    base = os.path.join(FIG, "fig3_bland_altman")
    for ext in ("png", "pdf"):
        fig.savefig(f"{base}.{ext}", dpi=600, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {base}.png/.pdf")


if __name__ == "__main__":
    main()

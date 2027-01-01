#!/usr/bin/env python3
"""Figure 2 — (a) float32 table-trig Lomb-Scargle spectrum overlaid on the
float64 NeuroKit2/astropy reference for one representative 5-min window,
with point-wise relative-difference strip; (b) measured execution time per
window, newlib vs cycle-domain table path (log scale).

Inputs are regenerated here so the script is self-contained:
  build/hrv_ref_fast psd data/nn/<rec>.csv 300 <win_start>
"""

import os
import subprocess
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec
import numpy as np
import pandas as pd
from astropy.timeseries import LombScargle

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
FIG = os.path.join(ROOT, "results", "figures")
BIN = os.path.join(ROOT, "build", "hrv_ref_fast")
os.makedirs(FIG, exist_ok=True)

REC = "fantasia_f1y07"
WIN_START = 2401.208
WIN_LEN = 300.0

BLUE = "#0072B2"      # Okabe-Ito blue  (library, float32)
GRAY = "#999999"      # reference / newlib
ORANGE = "#D55E00"    # Okabe-Ito vermillion (accents)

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


def library_psd():
    out = subprocess.run(
        [BIN, "psd", os.path.join(ROOT, "data", "nn", f"{REC}.csv"),
         str(WIN_LEN), str(WIN_START)],
        capture_output=True, text=True, check=True)
    return pd.read_csv(io.StringIO(out.stdout))


def reference_psd(freqs):
    arr = np.loadtxt(os.path.join(ROOT, "data", "nn", f"{REC}.csv"),
                     delimiter=",", skiprows=1)
    t, nn = arr[:, 0], arr[:, 1]
    sel = (t >= WIN_START) & (t < WIN_START + WIN_LEN)
    tw, nnw = t[sel], nn[sel]
    sig = nnw - nnw.mean()  # NeuroKit2 signal_psd constant detrend
    ls = LombScargle(tw, sig, normalization="psd")
    return ls.power(freqs), len(tw)


def main():
    lib = library_psd()
    f = lib.freq_hz.values
    p_lib = lib.psd.values
    p_ref, n_beats = reference_psd(f)
    rel = np.abs(p_lib - p_ref) / np.abs(p_ref)
    print(f"{REC} @ {WIN_START}: n={n_beats}, nf={len(f)}")
    print(f"rel diff: median={np.median(rel)*1e6:.1f} ppm, "
          f"mean={rel.mean()*1e6:.1f} ppm, max={rel.max()*1e6:.0f} ppm")

    fig = plt.figure(figsize=(7.1, 3.1), constrained_layout=True)
    gs = GridSpec(1, 2, figure=fig, width_ratios=[1.55, 1.0])
    gsa = GridSpecFromSubplotSpec(2, 1, subplot_spec=gs[0],
                                  height_ratios=[2.9, 1.0], hspace=0.09)
    ax = fig.add_subplot(gsa[0])
    axr = fig.add_subplot(gsa[1], sharex=ax)
    axb = fig.add_subplot(gs[1])

    # ---- (a) spectra ----
    bands = [(f[0], 0.04, "VLF", "#F2F2F2"),
             (0.04, 0.15, "LF", "#E8F1F8"),
             (0.15, 0.40, "HF", "#FBEEE4")]
    for lo, hi, name, color in bands:
        ax.axvspan(lo, hi, color=color, zorder=0)
        ax.annotate(name, xy=((lo + hi) / 2, 0.97), xycoords=("data", "axes fraction"),
                    ha="center", va="top", fontsize=7.5, color="#666666")
    ax.plot(f, p_ref, color=GRAY, lw=2.0, solid_capstyle="round",
            label="NeuroKit2 / astropy (float64)")
    ax.plot(f, p_lib, color=BLUE, lw=0.9, ls=(0, (4, 2)),
            label="This library, table trig (float32)")
    ax.set_yscale("log")
    ax.set_xlim(0, 0.5)
    ax.set_ylim(top=p_ref.max() * 12)  # headroom for band labels
    ax.set_ylabel("PSD (ms$^2$/Hz)")
    ax.tick_params(labelbottom=False)
    ax.legend(frameon=False, fontsize=7, loc="lower left",
              handlelength=1.8, borderaxespad=0.2)
    ax.set_title("(a)", loc="left", fontsize=10, fontweight="bold", pad=6)

    # ---- (a) residual strip ----
    axr.plot(f, rel * 1e6, color=BLUE, lw=0.7)
    axr.set_yscale("log")
    axr.set_ylim(1e-1, 1e5)
    axr.set_yticks([1e0, 1e2, 1e4])
    axr.set_xlabel("Frequency (Hz)")
    axr.set_ylabel("|Δ|/ref\n(ppm)", fontsize=7.5)
    axr.axhline(np.median(rel) * 1e6, color="#333333", lw=0.8,
                ls=(0, (5, 3)))
    axr.annotate(f"median {np.median(rel)*1e6:.0f} ppm",
                 xy=(0.015, 0.93), xycoords="axes fraction",
                 ha="left", va="top", fontsize=6.5, color="#333333",
                 bbox=dict(boxstyle="round,pad=0.15", fc="white",
                           ec="none", alpha=0.85))

    # ---- (b) execution time ----
    labels = ["newlib\nsinf/cosf", "This work\n(cycle-domain table)"]
    times = [1529.0, 64.3]
    cycles = ["97.9 M cycles", "4.11 M cycles"]
    colors = [GRAY, BLUE]
    y = [1, 0]
    axb.barh(y, times, color=colors, height=0.52, zorder=3)
    axb.set_xscale("log")
    axb.set_xlim(10, 4000)
    axb.set_yticks(y)
    axb.set_yticklabels(labels, fontsize=8)
    axb.set_xlabel("Execution time per 5-min window (ms)")
    for yi, tv, cv in zip(y, times, cycles):
        axb.annotate(f"{tv:,.4g} ms", xy=(tv, yi), xytext=(4, 5),
                     textcoords="offset points", va="center", fontsize=8,
                     fontweight="bold")
        axb.annotate(cv, xy=(tv, yi), xytext=(4, -6),
                     textcoords="offset points", va="center", fontsize=6.5,
                     color="#555555")
    axb.annotate("", xy=(64.3, 0.45), xytext=(1529, 0.45),
                 arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=1.4))
    axb.annotate("23.8×", xy=(np.sqrt(64.3 * 1529), 0.45), xytext=(0, 5),
                 textcoords="offset points", ha="center", fontsize=9.5,
                 fontweight="bold", color=ORANGE)
    axb.annotate("nRF52840 (Cortex-M4F, 64 MHz), measured\n"
                 "24 h continuous monitoring: 0.022% CPU duty cycle",
                 xy=(0.02, -0.32), xycoords="axes fraction", fontsize=6.8,
                 color="#555555", va="top")
    axb.set_ylim(-0.6, 1.6)
    axb.set_title("(b)", loc="left", fontsize=10, fontweight="bold", pad=6)

    base = os.path.join(FIG, "fig2_psd_performance")
    for ext in ("png", "pdf"):
        fig.savefig(f"{base}.{ext}", dpi=600, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {base}.png/.pdf")


if __name__ == "__main__":
    main()

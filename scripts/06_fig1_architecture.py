#!/usr/bin/env python3
"""Fig 1 — architecture block diagram of the streaming HRV pipeline."""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "results", "figures")
os.makedirs(FIG, exist_ok=True)

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Helvetica Neue", "Arial", "DejaVu Sans"]
plt.rcParams["font.monospace"] = ["Menlo", "DejaVu Sans Mono"]

INK = "#111111"
MUTED = "#444444"
EDGE = "#1A1A1A"
IO_FILL = "#F2F2F2"

fig, ax = plt.subplots(figsize=(7.0, 5.74))
ax.set_xlim(0, 100)
ax.set_ylim(0, 82)   # same unit scale on both axes
ax.axis("off")

# row metrics (axis units)
PAD_T, PAD_B = 1.6, 1.5
NAME_H, ROLE_H, LINE_H = 2.9, 2.6, 2.5

LCX, RCX = 26.5, 73.5   # column centers
BOX_W = 40.0


def block(cx, y_top, name, role, lines, face="white", mono=True,
          w=BOX_W, line_fs=6.6):
    """Sharp-cornered block with a name row, optional role row, detail rows."""
    h = PAD_T + NAME_H + (ROLE_H if role else 0) + LINE_H * len(lines) + PAD_B
    ax.add_patch(Rectangle((cx - w / 2, y_top - h), w, h,
                           facecolor=face, edgecolor=EDGE, linewidth=1.0))
    cy = y_top - PAD_T - NAME_H / 2
    ax.text(cx, cy, name, ha="center", va="center", fontsize=8.2,
            color=INK, fontweight="bold",
            family="monospace" if mono else "sans-serif")
    cy -= NAME_H / 2
    if role:
        cy -= ROLE_H / 2
        ax.text(cx, cy, role, ha="center", va="center", fontsize=6.9,
                color=INK)
        cy -= ROLE_H / 2
    for ln in lines:
        cy -= LINE_H / 2
        ax.text(cx, cy, ln, ha="center", va="center", fontsize=line_fs,
                color=MUTED)
        cy -= LINE_H / 2
    return y_top - h  # bottom edge


def arrow(x0, y0, x1, y1):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                 mutation_scale=9, linewidth=1.0,
                                 color=EDGE, shrinkA=0, shrinkB=0,
                                 capstyle="round", zorder=5))


def wire(xs, ys):
    ax.plot(xs, ys, color=EDGE, linewidth=1.0, solid_capstyle="round",
            zorder=4)


# ---------------------------------------------------------------- source ---
src_bottom = block(50, 81.2, "IBI source",
                   None, ["R-peak detection (ECG / PPG)"],
                   face=IO_FILL, mono=False, w=46.0)

# orthogonal fan-out: vertical drop, horizontal split, two entries
wire([50, 50], [src_bottom, 69.6])
wire([LCX, RCX], [69.6, 69.6])
ax.plot([50], [69.6], marker="o", markersize=3.0, color=EDGE, zorder=6)
arrow(LCX, 69.6, LCX, 61.0)
arrow(RCX, 69.6, RCX, 61.0)

ax.text(51.6, 71.2, "NN interval (ms) + beat timestamp",
        fontsize=6.8, color=MUTED, ha="left", va="center")
ax.text(LCX - 1.9, 63.6, "per beat\nO(1) time & memory",
        fontsize=6.5, color=MUTED, ha="right", va="center", style="italic",
        linespacing=1.35)
ax.text(RCX + 1.9, 63.6, "per analysis window\non demand",
        fontsize=6.5, color=MUTED, ha="left", va="center", style="italic",
        linespacing=1.35)

# ------------------------------------------------------ library boundary ---
ax.add_patch(FancyBboxPatch((3, 13.0), 94, 53.0,
                            boxstyle="square,pad=0",
                            facecolor="none", edgecolor="#555555",
                            linewidth=0.9, linestyle=(0, (5, 3))))
ax.text(8.5, 66.0, "hrv_lib", ha="center", va="center", fontsize=8.0,
        color=INK, fontweight="bold", family="monospace",
        bbox=dict(facecolor="white", edgecolor="none", pad=2.2))
ax.text(50, 13.0, "C99 · float32 · zero dynamic allocation · "
        "caller-provided state", ha="center", va="center",
        fontsize=6.3, color=MUTED,
        bbox=dict(facecolor="white", edgecolor="none", pad=2.0))

# ---------------------------------------------------- left: per-beat path ---
b = block(LCX, 61.0, "hrv_td", "streaming time domain",
          ["Welford running mean / variance",
           "32 B state · no series storage"])
arrow(LCX, b, LCX, 39.4)
b = block(LCX, 39.4, "hrv_sdann", "5-min segment statistics",
          ["SDANN · SDNN index · no segment history"])
arrow(LCX, b, LCX, 9.8)

# -------------------------------------------------- right: on-demand path ---
b = block(RCX, 61.0, "hrv_ringbuf", "(t, NN) sliding window",
          ["static ring buffer · overwrite-oldest · cap. 512"])
arrow(RCX, b, RCX, 46.7)
b = block(RCX, 46.7, "hrv_lomb", "Lomb–Scargle periodogram",
          ["floating-mean estimator · uneven sampling",
           "no interpolation · no FFT · O(1) memory"])
arrow(RCX, b, RCX, 29.9)
b = block(RCX, 29.9, "hrv_fd", "band integration",
          ["trapezoidal VLF / LF / HF / VHF"])
arrow(RCX, b, RCX, 9.8)

# --------------------------------------------------------------- outputs ---
block(LCX, 9.8, "time-domain indices", None,
      ["MeanNN · SDNN · RMSSD · pNN50 · SDANN · SDNNI"],
      face=IO_FILL, mono=False, line_fs=6.1)
block(RCX, 9.8, "frequency-domain indices", None,
      ["VLF · LF · HF · total power · LF/HF"],
      face=IO_FILL, mono=False)

for ext in ("png", "pdf"):
    fig.savefig(os.path.join(FIG, f"fig1_architecture.{ext}"), dpi=600,
                bbox_inches="tight", facecolor="white")
print("wrote fig1_architecture.png/.pdf")

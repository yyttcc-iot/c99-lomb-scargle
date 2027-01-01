#!/usr/bin/env python3
"""Graphical abstract — conventional cloud pipeline vs on-node HRV (hrv_lib).

MDPI spec: single image, >= 1100 x 560 px (w x h), legible at 400 x 200.
Output: 11.0 x 5.6 in @ 600 dpi ~= 6600 x 3360 px.
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "results", "figures")
os.makedirs(FIG, exist_ok=True)

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Helvetica Neue", "Arial", "DejaVu Sans"]
plt.rcParams["font.monospace"] = ["Menlo", "DejaVu Sans Mono"]

INK = "#1A1A1A"
MUTED = "#5A5A5A"
GRAY_TEXT = "#555555"
GRAY_EDGE = "#8A8A8A"
BLUE_EDGE, BLUE_DARK, BLUE_PANEL = "#0072B2", "#005B8F", "#EFF5FA"
VERMILION = "#B04A00"
GREEN = "#007A59"

fig, ax = plt.subplots(figsize=(11.0, 5.6))
ax.set_xlim(0, 200)
ax.set_ylim(0, 101.8)   # same unit scale on both axes
ax.axis("off")


def panel(y0, h, face, edge):
    ax.add_patch(FancyBboxPatch((4, y0), 192, h,
                                boxstyle="round,pad=0,rounding_size=1.6",
                                facecolor=face, edgecolor=edge, linewidth=0.8))


def node(cx, cy, w, h, title, subs, edge, title_color, title_fs=8.5,
         sub_fs=6.8):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                                boxstyle="round,pad=0,rounding_size=1.2",
                                facecolor="white", edgecolor=edge,
                                linewidth=1.2, zorder=3))
    ty = cy + (1.9 * len(subs)) / 2 + (1.4 if subs else 0)
    ax.text(cx, ty, title, ha="center", va="center", fontsize=title_fs,
            color=title_color, fontweight="bold", zorder=4)
    for i, s in enumerate(subs):
        ax.text(cx, ty - 3.4 - 3.2 * i, s, ha="center", va="center",
                fontsize=sub_fs, color=MUTED, zorder=4)


def arrow(x0, x1, y, color, label=None, lw=1.4):
    ax.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle="-|>",
                                 mutation_scale=13, linewidth=lw,
                                 color=color, shrinkA=0.5, shrinkB=0.5,
                                 zorder=2))
    if label:
        ax.text((x0 + x1) / 2, y + 2.9, label, ha="center", va="center",
                fontsize=7.0, color=MUTED, style="italic", zorder=4)


def ecg(cx, y, half_w, color, amp=1.0):
    xs = [-1.0, -0.42, -0.30, -0.18, -0.05, 0.08, 0.22, 0.42, 1.0]
    ys = [0.0, 0.0, 1.0, -1.4, 3.6, -2.2, 0.0, 0.0, 0.0]
    ax.plot([cx + u * half_w for u in xs], [y + v * amp for v in ys],
            color=color, linewidth=1.3, solid_capstyle="round", zorder=5)


def cloud(cx, cy):
    for x, y, r in ((cx - 7.5, cy - 1.0, 6.0), (cx, cy + 2.2, 7.6),
                    (cx + 7.5, cy - 1.0, 6.0)):
        ax.add_patch(Circle((x, y), r, facecolor="#E3E3E3",
                            edgecolor="none", zorder=2))
    ax.add_patch(Ellipse((cx, cy - 3.2), 27, 9, facecolor="#E3E3E3",
                         edgecolor="none", zorder=2))


def badge(x, w, num, sub, num_fs=11.0):
    ax.add_patch(FancyBboxPatch((x, 11), w, 14,
                                boxstyle="round,pad=0,rounding_size=1.2",
                                facecolor="white", edgecolor=BLUE_EDGE,
                                linewidth=1.2, zorder=3))
    ax.text(x + w / 2, 20.8, num, ha="center", va="center", fontsize=num_fs,
            color=BLUE_DARK, fontweight="bold", zorder=4)
    ax.text(x + w / 2, 15.0, sub, ha="center", va="center", fontsize=6.3,
            color=MUTED, zorder=4)


# -------------------------------------------------------------- headline ---
ax.text(5, 97.8, "Streaming HRV analysis on the wearable sensor node",
        ha="left", va="center", fontsize=13, color=INK, fontweight="bold")
ax.text(195, 97.8, "hrv_lib · C99 · zero dynamic allocation",
        ha="right", va="center", fontsize=9.5, color=BLUE_DARK,
        fontweight="bold", family="monospace")

# -------------------------------------------- top band: conventional way ---
panel(58, 34, "#F5F5F5", "#CCCCCC")
ax.text(8, 88.3, "CONVENTIONAL — cloud-dependent pipeline",
        ha="left", va="center", fontsize=8.5, color=GRAY_TEXT,
        fontweight="bold")

node(24, 72, 32, 18, "Wearable sensor", ["streams every raw beat"],
     GRAY_EDGE, INK)
ecg(24, 66.4, 9, VERMILION, amp=0.9)
node(94, 72, 36, 18, "Smartphone app", ["relays the raw stream"],
     GRAY_EDGE, INK)
cloud(140, 72)
ax.text(140, 74.2, "Cloud", ha="center", va="center", fontsize=8.5,
        color=INK, fontweight="bold", zorder=4)
ax.text(140, 70.8, "HRV analysis", ha="center", va="center", fontsize=7.0,
        color=GRAY_TEXT, zorder=4)
node(180, 72, 24, 18, "HRV indices", ["after cloud round-trip"],
     GRAY_EDGE, INK, sub_fs=6.4)

arrow(40, 76, 72, "#777777", "BLE — raw IBI stream")
arrow(112, 125, 72, "#777777")
arrow(154, 168, 72, "#777777")

ax.text(8, 61.0, "× continuous radio traffic      "
        "× connectivity required      "
        "× raw data leaves the device      "
        "× round-trip latency",
        ha="left", va="center", fontsize=7.2, color=VERMILION)

# ----------------------------------------- bottom band: this work (on-node) ---
panel(8, 46, BLUE_PANEL, "#B8CFE4")
ax.text(8, 50.0, "THIS WORK — HRV computed on the node",
        ha="left", va="center", fontsize=8.5, color=BLUE_DARK,
        fontweight="bold")

node(36, 37, 56, 18, "Wearable sensor node",
     ["hrv_lib — time + frequency domain",
      "Cortex-M4F @ 64 MHz, float32"],
     BLUE_EDGE, BLUE_DARK, title_fs=9.0, sub_fs=6.8)
ecg(36, 30.4, 12, BLUE_EDGE, amp=0.6)
node(118, 37, 44, 18, "HRV indices",
     ["SDNN · RMSSD · pNN50 · LF · HF · LF/HF"],
     BLUE_EDGE, BLUE_DARK, sub_fs=6.5)
arrow(64, 96, 37, BLUE_EDGE, "BLE — indices only")

ax.text(146, 40.4, "✓ works offline", ha="left", va="center",
        fontsize=7.5, color=GREEN, fontweight="bold",
        family="DejaVu Sans")
ax.text(146, 35.3, "✓ raw data stays on the device", ha="left",
        va="center", fontsize=7.5, color=GREEN, fontweight="bold",
        family="DejaVu Sans")

badge(8, 43, "23.8×", "Lomb–Scargle speed-up (table trig)")
badge(55, 43, "64.3 ms", "per 5-min window @ 64 MHz")
badge(102, 43, "6.5 KB flash · 5.2 KB RAM", "zero dynamic allocation",
      num_fs=9.5)
badge(149, 43, "r = 1.000000", "vs float64 reference, 10 indices",
      num_fs=10.0)

for ext in ("png", "pdf"):
    fig.savefig(os.path.join(FIG, f"graphical_abstract.{ext}"), dpi=600,
                bbox_inches="tight", facecolor="white")
print("wrote graphical_abstract.png/.pdf")

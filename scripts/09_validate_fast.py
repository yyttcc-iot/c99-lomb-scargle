#!/usr/bin/env python3
"""Accuracy ablation for the table-trig (HRV_LOMB_TRIG_TABLE=1) build:
run build/hrv_ref_fast over all recordings' FD windows and compare to
the NeuroKit2 ground truth. Writes results/tables/table2b_fast_trig.md."""

import glob
import io
import os
import subprocess

import numpy as np
import pandas as pd
from scipy.stats import pearsonr

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
NN_DIR = os.path.join(ROOT, "data", "nn")
RES = os.path.join(ROOT, "results")
TAB = os.path.join(RES, "tables")
BIN = os.path.join(ROOT, "build", "hrv_ref_fast")

frames = []
for path in sorted(glob.glob(os.path.join(NN_DIR, "*.csv"))):
    rec = os.path.splitext(os.path.basename(path))[0]
    stride = "300" if rec.startswith("fantasia") else "3600"
    out = subprocess.run([BIN, "fd", path, "300", stride],
                         capture_output=True, text=True, check=True)
    df = pd.read_csv(io.StringIO(out.stdout))
    df.insert(0, "record", rec)
    frames.append(df)
c_fd = pd.concat(frames)
c_fd.to_csv(os.path.join(RES, "c_fd_fast.csv"), index=False)

gt = pd.read_csv(os.path.join(RES, "gt_fd.csv"))
for df in (gt, c_fd):
    df["win_key"] = df["win_start"].round(3)
m = gt.merge(c_fd, on=["record", "win_key"], suffixes=("_gt", "_c"))
assert len(m) == len(gt), (len(m), len(gt))

rows = []
for name, col in [("VLF power", "vlf"), ("LF power", "lf"),
                  ("HF power", "hf"), ("LF/HF", "lfhf")]:
    ref = m[f"{col}_gt"].to_numpy()
    tst = m[f"{col}_c"].to_numpy()
    ok = np.isfinite(ref) & np.isfinite(tst)
    ref, tst = ref[ok], tst[ok]
    diff = tst - ref
    sd = diff.std(ddof=1)
    rows.append({
        "metric": name, "n": int(ok.sum()),
        "pearson_r": pearsonr(ref, tst)[0],
        "MAE": np.abs(diff).mean(),
        "MAPE_pct": 100 * np.mean(np.abs(diff) / np.abs(ref)),
        "bias": diff.mean(),
        "LoA_low": diff.mean() - 1.96 * sd,
        "LoA_high": diff.mean() + 1.96 * sd,
    })
t = pd.DataFrame(rows)
print(t.to_string(index=False, float_format=lambda v: f"{v:.6g}"))

with open(os.path.join(TAB, "table2b_fast_trig.md"), "w") as f:
    f.write("# Table 2b — Frequency-domain accuracy with table trig "
            "(HRV_LOMB_TRIG_TABLE=1, recommended MCU config)\n\n"
            "Same protocol as Table 2 (1316 five-minute windows); the "
            "Lomb inner loop uses the 1024-entry interpolated sine "
            "table instead of libm sinf/cosf.\n\n")
    f.write("| Metric | n | Pearson r | MAE | MAPE (%) | Bias | 95% LoA |\n")
    f.write("|---|---|---|---|---|---|---|\n")
    for _, r in t.iterrows():
        f.write(f"| {r['metric']} | {r['n']} | {r['pearson_r']:.6f} | "
                f"{r['MAE']:.4g} | {r['MAPE_pct']:.4g} | {r['bias']:+.4g} | "
                f"[{r['LoA_low']:+.4g}, {r['LoA_high']:+.4g}] |\n")
print("wrote table2b_fast_trig.md")

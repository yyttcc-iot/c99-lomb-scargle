#!/usr/bin/env python3
"""NeuroKit2 ground truth for all recordings.

Time domain: whole recording -> MeanNN, SDNN, RMSSD, pNN50, SDANN5, SDNNI5.
Frequency domain: 5-min windows (stride 300 s for Fantasia, 3600 s for
nsrdb) -> VLF, LF, HF, TP, LFHF via Lomb-Scargle without interpolation.

Window selection matches test/hrv_ref.c exactly:
  start_k = t[0] + k*stride ; include beats with start <= t < start+300 ;
  valid iff n >= 64 and (t_last - t_first) >= 0.8*300.
"""

import glob
import os
import sys
import warnings

import numpy as np
import pandas as pd
import neurokit2 as nk

warnings.filterwarnings("ignore")

HERE = os.path.dirname(os.path.abspath(__file__))
NN_DIR = os.path.join(HERE, "..", "data", "nn")
OUT_DIR = os.path.join(HERE, "..", "results")
os.makedirs(OUT_DIR, exist_ok=True)

WIN_LEN = 300.0
MIN_BEATS = 64
MIN_COVERAGE = 0.8 * WIN_LEN

td_rows = []
fd_rows = []

files = sorted(glob.glob(os.path.join(NN_DIR, "*.csv")))
for path in files:
    rec = os.path.splitext(os.path.basename(path))[0]
    arr = np.loadtxt(path, delimiter=",", skiprows=1)
    t, nn = arr[:, 0], arr[:, 1]

    # ---- time domain, whole recording ----
    out = nk.hrv_time({"RRI": nn, "RRI_Time": t})
    td_rows.append({
        "record": rec,
        "n": len(nn),
        "mean_nn": float(out["HRV_MeanNN"].iloc[0]),
        "sdnn": float(out["HRV_SDNN"].iloc[0]),
        "rmssd": float(out["HRV_RMSSD"].iloc[0]),
        "pnn50": float(out["HRV_pNN50"].iloc[0]),
        "sdann": float(out["HRV_SDANN5"].iloc[0]),
        "sdnni": float(out["HRV_SDNNI5"].iloc[0]),
    })

    # ---- frequency domain, 5-min windows ----
    stride = 300.0 if rec.startswith("fantasia") else 3600.0
    k = 0
    n_win = 0
    while True:
        start = t[0] + k * stride
        if start + WIN_LEN > t[-1] + 1e-9:
            break
        k += 1
        sel = (t >= start) & (t < start + WIN_LEN)
        m = int(sel.sum())
        if m < MIN_BEATS:
            continue
        tw, nnw = t[sel], nn[sel]
        if tw[-1] - tw[0] < MIN_COVERAGE:
            continue
        f = nk.hrv_frequency({"RRI": nnw, "RRI_Time": tw},
                             psd_method="lomb", interpolation_rate=None,
                             normalize=False, silent=True)
        fd_rows.append({
            "record": rec,
            "win_start": start,
            "n": m,
            "vlf": float(f["HRV_VLF"].iloc[0]),
            "lf": float(f["HRV_LF"].iloc[0]),
            "hf": float(f["HRV_HF"].iloc[0]),
            "tp": float(f["HRV_TP"].iloc[0]),
            "lfhf": float(f["HRV_LFHF"].iloc[0]),
        })
        n_win += 1
    print(f"{rec}: n={len(nn)} fd_windows={n_win}", flush=True)

pd.DataFrame(td_rows).to_csv(os.path.join(OUT_DIR, "gt_td.csv"), index=False)
pd.DataFrame(fd_rows).to_csv(os.path.join(OUT_DIR, "gt_fd.csv"), index=False)
print(f"wrote {len(td_rows)} td rows, {len(fd_rows)} fd rows")

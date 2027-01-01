#!/usr/bin/env python3
"""Run the C reference harness (build/hrv_ref) over all recordings and
collect its outputs into results/c_td.csv and results/c_fd.csv."""

import glob
import io
import os
import subprocess

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
NN_DIR = os.path.join(ROOT, "data", "nn")
OUT_DIR = os.path.join(ROOT, "results")
BIN = os.path.join(ROOT, "build", "hrv_ref")

td_frames = []
fd_frames = []

for path in sorted(glob.glob(os.path.join(NN_DIR, "*.csv"))):
    rec = os.path.splitext(os.path.basename(path))[0]
    stride = "300" if rec.startswith("fantasia") else "3600"

    out = subprocess.run([BIN, "td", path], capture_output=True, text=True,
                         check=True)
    df = pd.read_csv(io.StringIO(out.stdout))
    df.insert(0, "record", rec)
    td_frames.append(df)

    out = subprocess.run([BIN, "fd", path, "300", stride],
                         capture_output=True, text=True, check=True)
    df = pd.read_csv(io.StringIO(out.stdout))
    df.insert(0, "record", rec)
    fd_frames.append(df)
    print(f"{rec}: fd_windows={len(df)}", flush=True)

pd.concat(td_frames).to_csv(os.path.join(OUT_DIR, "c_td.csv"), index=False)
pd.concat(fd_frames).to_csv(os.path.join(OUT_DIR, "c_fd.csv"), index=False)
print("done")

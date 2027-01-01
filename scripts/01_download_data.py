#!/usr/bin/env python3
"""Download beat annotations from PhysioNet (MIT-BIH NSR + Fantasia) and
export per-recording NN-interval series as CSV.

Output format (data/nn/<db>_<record>.csv):
    t_sec,nn_ms
where t_sec is the time of the beat that *ends* the NN interval, measured
from the start of the recording, and nn_ms is the NN interval in ms.
Only intervals between two consecutive normal ('N') beats are kept, so the
series is unevenly sampled (gaps where ectopic/artifact beats were removed)
-- exactly the input the Lomb-Scargle path is designed for.
"""

import os
import sys

import numpy as np
import wfdb

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
NN_DIR = os.path.join(DATA, "nn")
os.makedirs(NN_DIR, exist_ok=True)

NSRDB_RECORDS = [
    "16265", "16272", "16273", "16420", "16483", "16539",
    "16773", "16786", "16795", "17052", "17453", "18177",
    "18184", "19088", "19090", "19093", "19140", "19830",
]

FANTASIA_RECORDS = [
    f"f{g}{a}{i:02d}" for g in (1, 2) for a in ("o", "y") for i in range(1, 11)
]

JOBS = [("nsrdb", r, "atr") for r in NSRDB_RECORDS] + [
    ("fantasia", r, "ecg") for r in FANTASIA_RECORDS
]


def process(db: str, rec: str, ext: str) -> str:
    out_path = os.path.join(NN_DIR, f"{db}_{rec}.csv")
    if os.path.exists(out_path):
        return f"skip {db}/{rec} (exists)"
    hea = wfdb.rdheader(rec, pn_dir=db)
    fs = float(hea.fs)
    ann = wfdb.rdann(rec, ext, pn_dir=db)
    sym = np.asarray(ann.symbol)
    sample = np.asarray(ann.sample, dtype=np.int64)
    is_n = sym == "N"
    # NN interval: between consecutive annotations that are BOTH 'N' and
    # adjacent in the full annotation stream (no ectopic in between).
    keep = is_n[1:] & is_n[:-1]
    t_beat = sample / fs
    nn_ms = np.diff(t_beat) * 1000.0
    t_end = t_beat[1:]
    nn_ms = nn_ms[keep]
    t_end = t_end[keep]
    # Basic physiological sanity filter (annotation glitches): 250-2500 ms
    ok = (nn_ms >= 250.0) & (nn_ms <= 2500.0)
    nn_ms, t_end = nn_ms[ok], t_end[ok]
    arr = np.column_stack([t_end, nn_ms / 1.0])
    np.savetxt(out_path, arr, delimiter=",", header="t_sec,nn_ms",
               comments="", fmt="%.6f")
    return f"done {db}/{rec}: {len(nn_ms)} NN intervals, fs={fs}"


def main() -> int:
    failures = []
    for db, rec, ext in JOBS:
        try:
            print(process(db, rec, ext), flush=True)
        except Exception as exc:  # noqa: BLE001
            failures.append((db, rec, str(exc)))
            print(f"FAIL {db}/{rec}: {exc}", flush=True)
    print(f"\n{len(JOBS) - len(failures)}/{len(JOBS)} records OK")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Generate golden values for the C unit tests using NeuroKit2/astropy."""

import numpy as np
import neurokit2 as nk
from neurokit2.hrv.hrv_time import _sdann, _sdnni

# ---------------- SDANN golden (test_sdann.c) ----------------
n = 2000
i = np.arange(n)
nn = 800.0 + 100.0 * np.sin(2 * np.pi * i / 37.0) + 50.0 * np.sin(
    2 * np.pi * i / 563.0)
t = np.cumsum(nn) / 1000.0  # rri_time in s (ends of intervals)

sdann5 = _sdann(nn, rri_time=t, window=5)
sdnni5 = _sdnni(nn, rri_time=t, window=5)
print(f"SDANN5 = {sdann5:.9f}")
print(f"SDNNI5 = {sdnni5:.9f}")

# cross-check with public API
out = nk.hrv_time({"RRI": nn, "RRI_Time": t})
print("nk SDANN5/SDNNI5:", float(out["HRV_SDANN5"].iloc[0]),
      float(out["HRV_SDNNI5"].iloc[0]))
print("nk MeanNN/SDNN/RMSSD/pNN50:",
      float(out["HRV_MeanNN"].iloc[0]), float(out["HRV_SDNN"].iloc[0]),
      float(out["HRV_RMSSD"].iloc[0]), float(out["HRV_pNN50"].iloc[0]))

# ---------------- Lomb golden (test_lomb.c) ----------------
m = 333
j = np.arange(m)
t2 = 0.9 * j + 0.05 * np.sin(3.0 * j)
y2 = 800.0 + 50.0 * np.sin(2 * np.pi * 0.1 * t2) + 20.0 * np.sin(
    2 * np.pi * 0.3 * t2)

out2 = nk.hrv_frequency({"RRI": y2, "RRI_Time": t2}, psd_method="lomb",
                        interpolation_rate=None, normalize=False, silent=True)
vlf = float(out2["HRV_VLF"].iloc[0])
lf = float(out2["HRV_LF"].iloc[0])
hf = float(out2["HRV_HF"].iloc[0])
lfhf = float(out2["HRV_LFHF"].iloc[0])
print(f"LOMB VLF={vlf:.6f} LF={lf:.6f} HF={hf:.6f} LFHF={lfhf:.9f}")

N = len(y2)
fmin = (2 * np.median(np.diff(t2))) / (N / 2)
baseline = t2.max() - t2.min()
df = 1.0 / (5.0 * baseline)
nf_to_half = int(np.floor((0.5 * (1 + 1e-6) - fmin) / df)) + 1
print(f"fmin={fmin:.9f} df={df:.9e} nf(<=0.5Hz)={nf_to_half}")

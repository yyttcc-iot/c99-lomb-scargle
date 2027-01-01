#!/usr/bin/env python3
"""Verify that a hand-rolled generalized Lomb-Scargle (the exact algorithm to
be implemented in C) reproduces NeuroKit2's lomb pipeline numerically."""

import numpy as np
import neurokit2 as nk
from astropy.timeseries import LombScargle

rng = np.random.default_rng(42)

# Synthetic 5-min RR series: 900ms mean, LF (0.095 Hz) + HF (0.275 Hz) modulation
n = 340
rr = np.empty(n)
t = np.empty(n)
cur = 0.0
for i in range(n):
    rrv = 0.9 + 0.04 * np.sin(2 * np.pi * 0.095 * cur) + 0.03 * np.sin(
        2 * np.pi * 0.275 * cur) + 0.005 * rng.standard_normal()
    cur += rrv
    t[i] = cur
    rr[i] = rrv * 1000.0
mask = t <= 300.0
rr, t = rr[mask], t[mask]
print(f"n={len(rr)} duration={t[-1]-t[0]:.1f}s")

# --- NeuroKit2 ground truth ---
out = nk.hrv_frequency({"RRI": rr, "RRI_Time": t}, psd_method="lomb",
                       interpolation_rate=None, normalize=False, silent=True)
print("NK:", out[["HRV_VLF", "HRV_LF", "HRV_HF", "HRV_LFHF"]].to_string(index=False))

# --- Replicate NK pipeline manually ---
y = rr - np.mean(rr)                      # NK signal_psd centers
N = len(y)
min_frequency = (2 * np.median(np.diff(t))) / (N / 2)   # NK 'default' rule, sampling_rate None
print(f"min_frequency={min_frequency:.6f}")

# astropy autofrequency replication
baseline = t.max() - t.min()
samples_per_peak = 5
df = 1.0 / (samples_per_peak * baseline)
avg_nyquist = 0.5 * N / baseline
fmax_auto = 5 * avg_nyquist
Nf = 1 + int(np.round((fmax_auto - min_frequency) / df))
freqs = min_frequency + df * np.arange(Nf)

f_ast, p_ast = LombScargle(t, y, normalization="psd").autopower(minimum_frequency=min_frequency)
assert len(f_ast) == Nf and np.allclose(f_ast, freqs), (len(f_ast), Nf)

# --- Hand-rolled GLS (float64 reference of the C algorithm) ---
def gls_psd(t, y, freqs):
    N = len(y)
    y = y - np.mean(y)          # center (astropy center_data)
    psd = np.empty(len(freqs))
    for k, f in enumerate(freqs):
        w = 2 * np.pi * f
        wt = w * t
        s, c = np.sin(wt), np.cos(wt)
        S, C = s.sum(), c.sum()
        S2 = 2.0 * np.sum(s * c)
        C2 = np.sum(c * c - s * s)
        tan2wtau_num = S2 - 2.0 * S * C / N
        tan2wtau_den = C2 - (C * C - S * S) / N
        wtau = 0.5 * np.arctan2(tan2wtau_num, tan2wtau_den)
        cwt, swt = np.cos(wtau), np.sin(wtau)
        # rotate: cos(wt - wtau), sin(wt - wtau)
        ct = c * cwt + s * swt
        st = s * cwt - c * swt
        YC = np.sum(y * ct)
        YS = np.sum(y * st)
        CC = np.sum(ct * ct) - np.sum(ct) ** 2 / N
        SS = np.sum(st * st) - np.sum(st) ** 2 / N
        psd[k] = 0.5 * (YC * YC / CC + YS * YS / SS)
    return psd

p_mine = gls_psd(t, y, freqs)
rel = np.abs(p_mine - p_ast) / (np.abs(p_ast) + 1e-12)
print(f"GLS vs astropy: max_rel_err={rel.max():.2e} median={np.median(rel):.2e}")

# --- Band integration NK-style ---
def band_power(freqs, psd, lo, hi, fmin, fmax):
    m = (freqs >= fmin) & (freqs <= fmax)
    f2, p2 = freqs[m], psd[m]
    w = (f2 >= lo) & (f2 < hi)
    return np.trapezoid(p2[w], f2[w])

bands = {"VLF": (0.0033, 0.04), "LF": (0.04, 0.15), "HF": (0.15, 0.4)}
for name, (lo, hi) in bands.items():
    bp = band_power(freqs, p_mine, lo, hi, 0.0, 0.5)
    print(f"mine {name}: {bp:.4f}  NK: {out['HRV_' + name].iloc[0]:.4f}  "
          f"rel={(bp - out['HRV_' + name].iloc[0]) / out['HRV_' + name].iloc[0]:.2e}")

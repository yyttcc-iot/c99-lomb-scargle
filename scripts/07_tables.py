#!/usr/bin/env python3
"""Generate paper tables 1, 3, 4, 5 as Markdown (Table 2 comes from
05_compare.py, Table 2b from 09_validate_fast.py).

Tables 3/4 are built from the measured nRF52840 DWT cycle counts in
results/mcu_bench_raw.txt (libm trig) and results/mcu_bench_fast_raw.txt
(table trig, HRV_LOMB_TRIG_TABLE=1), captured from benchmark/xiao_arduino
on a Seeed XIAO nRF52840 Plus."""

import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
RES = os.path.join(ROOT, "results")
TAB = os.path.join(RES, "tables")
os.makedirs(TAB, exist_ok=True)

CPU_HZ = 64e6
I_ACTIVE_A = 3.3e-3   # nRF52840 datasheet, CPU from flash w/ cache, DC/DC
V_SUPPLY = 3.3

N_IBI = 300           # benchmark window size


def parse_bench(path):
    vals = {}
    with open(path) as f:
        for ln in f:
            m = re.match(r"([A-Za-z0-9_]+) (\d+)", ln.strip())
            if m:
                vals[m.group(1)] = int(m.group(2))
    return vals


mcu = parse_bench(os.path.join(RES, "mcu_bench_raw.txt"))
mcu_fast = parse_bench(os.path.join(RES, "mcu_bench_fast_raw.txt"))

# desktop sanity numbers
bench = subprocess.run([os.path.join(ROOT, "build", "hrv_bench_desktop")],
                       capture_output=True, text=True, check=True).stdout


def grab(pattern):
    m = re.search(pattern, bench)
    return m.group(1) if m else "?"


def us(cycles):
    return cycles / CPU_HZ * 1e6


def energy(cycles):
    """Energy in joules for `cycles` at 64 MHz, 3.3 mA, 3.3 V."""
    return cycles / CPU_HZ * I_ACTIVE_A * V_SUPPLY


def fmt_e(j):
    if j < 1e-6:
        return f"{j * 1e9:.1f} nJ"
    if j < 1e-3:
        return f"{j * 1e6:.1f} uJ"
    return f"{j * 1e3:.2f} mJ"


td_beat = mcu["TD_PUSH300"] / N_IBI
sd_beat = mcu["SDANN_PUSH300"] / N_IBI

desk_td = grab(r"hrv_td_push\s*:\s*([\d.]+) ns")
desk_sd = grab(r"hrv_sdann_push\s*:\s*([\d.]+) ns")
desk_lomb = grab(r"hrv_lomb_psd 300x128\s*:\s*([\d.]+) ms")
desk_fd = grab(r"hrv_fd_integrate 128\s*:\s*([\d.]+) ns")

with open(os.path.join(TAB, "table1_metrics.md"), "w") as f:
    f.write("""# Table 1 — Implemented metrics

| Metric | Domain | Definition | Algorithm | Complexity / beat | State |
|---|---|---|---|---|---|
| MeanNN | time | mean of NN intervals | Welford running mean | O(1) | shared 32 B (`hrv_td_ctx_t`) |
| SDNN | time | SD of NN intervals (ddof=1) | Welford running variance | O(1) | shared 32 B |
| RMSSD | time | RMS of successive NN differences | running mean of squared diffs | O(1) | shared 32 B |
| pNN50 | time | % successive diffs > 50 ms | counters | O(1) | shared 32 B |
| SDANN | time | SD of 5-min segment mean NN | streaming segment Welford | O(1) | shared 64 B (`hrv_sdann_ctx_t`) |
| SDNN index | time | mean of 5-min segment SDNN | streaming segment Welford | O(1) | shared 64 B |
| VLF power | frequency | 0.0033-0.04 Hz band power | Lomb-Scargle + trapezoid | O(N·Nf) / window | window buffers |
| LF power | frequency | 0.04-0.15 Hz band power | Lomb-Scargle + trapezoid | O(N·Nf) / window | window buffers |
| HF power | frequency | 0.15-0.4 Hz band power | Lomb-Scargle + trapezoid | O(N·Nf) / window | window buffers |
| LF/HF | frequency | ratio of LF to HF power | derived | O(1) | — |

Window buffers: 2 ring buffers (t, NN) of `HRV_CFG_WINDOW_MAX_IBI`
floats (default 512 → 2 x 2052 B) plus the caller's frequency grid /
PSD arrays (`n_freq` floats each, e.g. 128 → 512 B each).
""")

with open(os.path.join(TAB, "table3_benchmark.md"), "w") as f:
    f.write(f"""# Table 3 — MCU benchmark (measured)

Board: Seeed XIAO nRF52840 Plus (nRF52840, Cortex-M4F @ 64 MHz,
hard-float). DWT cycle counter, minimum of 5 runs (filters interrupt
inflation). Toolchain: arm-none-eabi-gcc 9.2.1, -Os (Arduino/Adafruit
nRF52 core 1.1.13). Desktop column: Apple silicon, clang -O2 (sanity
reference only).

| Operation | Cycles | Time @ 64 MHz | Desktop |
|---|---|---|---|
| Time-domain push (per beat, amortized x300) | {td_beat:.0f} | {us(td_beat):.2f} us | {desk_td} ns |
| Time-domain result snapshot | {mcu["TD_RESULT"]} | {us(mcu["TD_RESULT"]):.2f} us | — |
| SDANN push (per beat, amortized x300) | {sd_beat:.0f} | {us(sd_beat):.2f} us | {desk_sd} ns |
| SDANN segment close (isolated) | {mcu["SDANN_CLOSE"]} | {us(mcu["SDANN_CLOSE"]):.2f} us | — |
| Lomb-Scargle 300 IBI x 128 freq, libm trig | {mcu["LOMB_300x128"]:,} | {mcu["LOMB_300x128"] / CPU_HZ * 1e3:.0f} ms | {desk_lomb} ms |
| Lomb-Scargle 300 IBI x 128 freq, table trig | {mcu_fast["LOMB_300x128"]:,} | {mcu_fast["LOMB_300x128"] / CPU_HZ * 1e3:.1f} ms | — |
| Band integration (128 bins) | {mcu["FD_INT128"]:,} | {us(mcu["FD_INT128"]):.0f} us | {desk_fd} ns |

Table trig (`HRV_LOMB_TRIG_TABLE=1`) is
{mcu["LOMB_300x128"] / mcu_fast["LOMB_300x128"]:.1f}x faster than
newlib sinf/cosf with no measurable accuracy loss (Table 2b;
on-device band powers agree with the desktop build within 2 ppm).

| Footprint (arm-none-eabi-gcc 9.2.1 -Os, measured) | .text | .data | .bss |
|---|---|---|---|
| Library total, libm trig | 2,364 B | 0 | 0 |
| Library total, table trig (incl. 4.1 KB sine table) | 6,528 B | 0 | 0 |
| — hrv_td | 320 B | 0 | 0 |
| — hrv_sdann | 636 B | 0 | 0 |
| — hrv_ringbuf | 200 B | 0 | 0 |
| — hrv_lomb (libm / table) | 824 / 4,988 B | 0 | 0 |
| — hrv_fd | 384 B | 0 | 0 |

| RAM (caller-provided state) | Bytes |
|---|---|
| Time domain + SDANN contexts | 96 |
| (t, NN) window buffers, 512 samples | 4,104 |
| Frequency grid + PSD, 128 bins | 1,024 |

The library itself contributes zero static RAM (.data + .bss = 0);
all state lives in caller-provided structures.
""")

lomb_fast = mcu_fast["LOMB_300x128"] + mcu["FD_INT128"]
beat_cyc = td_beat + sd_beat
day_beats = 86400  # 60 bpm
day_windows = 288  # one 5-min window per 5 min
day_cyc = day_beats * beat_cyc + day_windows * lomb_fast
duty = (day_cyc / CPU_HZ) / 86400

with open(os.path.join(TAB, "table4_energy.md"), "w") as f:
    f.write(f"""# Table 4 — Energy estimation (nRF52840)

Model: `E = cycles / 64 MHz x I_active x V`, I_active = 3.3 mA
(datasheet: CPU from flash with cache, DC/DC regulator), V = 3.3 V.
Cycle counts are the measured values of Table 3 (table-trig
configuration for the frequency domain).

| Operation | Cycles | Time | Energy |
|---|---|---|---|
| Per beat: time domain + SDANN push | {beat_cyc:.0f} | {us(beat_cyc):.2f} us | {fmt_e(energy(beat_cyc))} |
| Per 5-min window: Lomb 300x128 + band integration | {lomb_fast:,} | {lomb_fast / CPU_HZ * 1e3:.1f} ms | {fmt_e(energy(lomb_fast))} |
| 24 h continuous monitoring (60 bpm, 288 windows) | {day_cyc / 1e9:.2f} G | {day_cyc / CPU_HZ:.1f} s active | {fmt_e(energy(day_cyc))} |

CPU duty cycle for full 24/7 HRV analysis: **{duty * 100:.3f} %** —
HRV computation is energy-negligible next to the sensing front-end
and BLE radio. (A 40 mAh coin cell stores ~475 J; one day of HRV
math costs {fmt_e(energy(day_cyc))}.)
""")

with open(os.path.join(TAB, "table5_comparison.md"), "w") as f:
    f.write("""# Table 5 — Feature comparison

| Feature | This library | Rodriguez et al. 2018 (STM32) | cardio-rs (Rust) | NeuroKit2 (Python) |
|---|---|---|---|---|
| Target platform | Cortex-M (C99) | STM32 MCU | desktop/server | desktop |
| Open source | yes (MIT) | no | yes | yes |
| Spectral method | Lomb-Scargle (GLS) | Welch (interpolated) | Welch | Welch/Lomb/Burg/MT |
| Needs resampling/interpolation | no | yes | yes | for Welch yes |
| Streaming O(1) time domain | yes | no (batch) | no | no |
| SDANN / SDNN index | yes (streaming) | no | no | yes (batch) |
| Dynamic allocation | none | n/a | heap | heap |
| Quantitative validation vs reference | 58 PhysioNet recs vs NeuroKit2 | limited | no | is the reference |
| MCU cycle/RAM/energy benchmark | yes (nRF52840, measured) | partial | no | n/a |

> Verify the Rodriguez 2018 and cardio-rs rows against the sources
> before submission (entries follow the project notes in TODO.md).
""")

print("wrote table1/3/4/5 markdown to results/tables/")

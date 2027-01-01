# nRF52840 cycle-count benchmark

Firmware measuring per-operation CPU cycles of the HRV library with
the Cortex-M4 DWT cycle counter, on the Seeed XIAO nRF52840
(nRF52840, Cortex-M4F, 64 MHz).

## Build & flash (Zephyr)

```sh
# in a Zephyr workspace (zephyr v3.6+)
west build -b xiao_ble/nrf52840 path/to/hrv_lib/benchmark/nrf52840
west flash          # or copy build/zephyr/zephyr.uf2 to the UF2 bootloader drive
```

Open the USB serial console (115200 8N1); the benchmark prints one
line per measurement and exits.

## Measurements produced

| Operation | What it measures |
|---|---|
| `hrv_td_push (x300)` | amortized per-beat cost of the streaming time domain |
| `hrv_td_result` | snapshot cost |
| `hrv_sdann_push (x300)` | amortized per-beat cost incl. segment bookkeeping |
| `hrv_sdann segment close` | isolated cost of closing a 5-min segment |
| `hrv_lomb_psd 300x128` | full Lomb-Scargle periodogram, 300 IBI x 128 freqs |
| `hrv_fd_integrate 128` | band-power integration over 128 bins |

## RAM / Flash footprint

```sh
arm-none-eabi-size build/zephyr/zephyr.elf          # whole app
# library-only footprint: build the five hrv_*.c objects and sum
arm-none-eabi-size build/modules/**/hrv_*.o
```

## Energy estimation

`E = cycles / 64 MHz x I_active x V`, with `I_active` from the
nRF52840 datasheet for the chosen regulator configuration
(e.g. ~3.3 mA at 3.3 V, DC/DC, running from flash with cache).
For measured (not estimated) figures use a Nordic Power Profiler
Kit II on the XIAO's power rail.

## Optional: CMSIS-DSP trig

Compile the library with `-DHRV_USE_CMSIS_DSP` and link CMSIS-DSP to
use `arm_sin_f32`/`arm_cos_f32` table-based trig instead of libm
`sinf`/`cosf`. With CMSIS-DSP, wrap phases before calling
(`hrv_lomb.c` keeps `w*(t-t0)` bounded by referencing t to the window
start, but for windows much longer than 5 min verify the phase
magnitude stays within the precision the tables assume).

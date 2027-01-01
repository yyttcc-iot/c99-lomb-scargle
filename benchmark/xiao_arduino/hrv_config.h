/*
 * hrv_config.h — compile-time configuration for the HRV library.
 *
 * All buffers are statically sized; the library performs no dynamic
 * memory allocation. Override any macro from the build system
 * (e.g. -DHRV_CFG_WINDOW_MAX_IBI=256) to tune memory use.
 */
#ifndef HRV_CONFIG_H
#define HRV_CONFIG_H

/* Maximum number of inter-beat intervals held in an analysis window
 * (ring buffer capacity). 512 covers > 6 min at 100 bpm. */
#ifndef HRV_CFG_WINDOW_MAX_IBI
#define HRV_CFG_WINDOW_MAX_IBI 512
#endif

/* SDANN / SDNN-index segment length in milliseconds (5 min standard). */
#ifndef HRV_CFG_SEGMENT_MS
#define HRV_CFG_SEGMENT_MS 300000.0f
#endif

/* pNN50 threshold in milliseconds. */
#ifndef HRV_CFG_PNN_THRESHOLD_MS
#define HRV_CFG_PNN_THRESHOLD_MS 50.0f
#endif

/* Frequency band edges in Hz (defaults follow NeuroKit2 / Task Force 1996). */
#ifndef HRV_CFG_VLF_LO
#define HRV_CFG_VLF_LO 0.0033f
#endif
#ifndef HRV_CFG_VLF_HI
#define HRV_CFG_VLF_HI 0.04f
#endif
#ifndef HRV_CFG_LF_HI
#define HRV_CFG_LF_HI 0.15f
#endif
#ifndef HRV_CFG_HF_HI
#define HRV_CFG_HF_HI 0.4f
#endif
#ifndef HRV_CFG_VHF_HI
#define HRV_CFG_VHF_HI 0.5f
#endif

/* Trigonometric backend for the Lomb-Scargle inner loop.
 *
 * HRV_LOMB_TRIG_TABLE=1 replaces libm sinf/cosf with a 1024-entry
 * sine table + linear interpolation (~4 KB flash, max abs error
 * ~5e-6), evaluated via phase wrapping in cycle units. On Cortex-M
 * this is 1-2 orders of magnitude faster than newlib sinf/cosf and
 * is the recommended embedded configuration. Default off: the libm
 * path is bit-identical to the desktop validation build. */
#ifndef HRV_LOMB_TRIG_TABLE
#define HRV_LOMB_TRIG_TABLE 0
#endif

/* Alternatively, with CMSIS-DSP available, define HRV_USE_CMSIS_DSP
 * to use arm_sin_f32/arm_cos_f32 for the generic HRV_SINF/HRV_COSF
 * macros; otherwise the C library sinf/cosf is used. */
#ifdef HRV_USE_CMSIS_DSP
#include "arm_math.h"
#define HRV_SINF(x) arm_sin_f32(x)
#define HRV_COSF(x) arm_cos_f32(x)
#else
#include <math.h>
#define HRV_SINF(x) sinf(x)
#define HRV_COSF(x) cosf(x)
#endif

#endif /* HRV_CONFIG_H */

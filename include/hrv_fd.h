/*
 * hrv_fd.h — frequency-domain band powers from a PSD: trapezoidal
 * integration of VLF / LF / HF / VHF bands plus total power and
 * LF/HF ratio.
 *
 * Band semantics match NeuroKit2 signal_power(): a grid point f
 * belongs to band [lo, hi) iff lo <= f < hi, and integration is the
 * trapezoidal rule over the included points only.
 */
#ifndef HRV_FD_H
#define HRV_FD_H

#include <stdint.h>

#include "hrv_config.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float vlf;         /* ms^2, [HRV_CFG_VLF_LO, HRV_CFG_VLF_HI) */
    float lf;          /* ms^2, [HRV_CFG_VLF_HI, HRV_CFG_LF_HI)  */
    float hf;          /* ms^2, [HRV_CFG_LF_HI,  HRV_CFG_HF_HI)  */
    float vhf;         /* ms^2, [HRV_CFG_HF_HI,  HRV_CFG_VHF_HI) */
    float total_power; /* vlf + lf + hf + vhf (NAN bands skipped) */
    float lf_hf;       /* LF / HF ratio */
} hrv_fd_result_t;

/* Integrate band powers from PSD samples on an ascending frequency
 * grid. Bands with no grid points (or zero power) are NAN, matching
 * NeuroKit2. */
hrv_fd_result_t hrv_fd_integrate(const float *freq_hz, const float *psd,
                                 uint16_t n_freq);

#ifdef __cplusplus
}
#endif

#endif /* HRV_FD_H */

#include "hrv_fd.h"

#include <math.h>

/* Trapezoidal integral over grid points with lo <= f < hi.
 * Returns NAN when fewer than two points fall in the band or the
 * integral is exactly zero (NeuroKit2 semantics). */
static float band_power(const float *f, const float *p, uint16_t n,
                        float lo, float hi)
{
    float acc = 0.0f;
    uint16_t in_band = 0;
    for (uint16_t k = 0; k + 1 < n; k++) {
        if (f[k] >= lo && f[k] < hi) {
            in_band++;
            if (f[k + 1] >= lo && f[k + 1] < hi) {
                acc += 0.5f * (p[k] + p[k + 1]) * (f[k + 1] - f[k]);
            }
        }
    }
    if (n >= 1 && f[n - 1] >= lo && f[n - 1] < hi) {
        in_band++;
    }
    if (in_band == 0 || acc == 0.0f) {
        return NAN;
    }
    return acc;
}

hrv_fd_result_t hrv_fd_integrate(const float *freq_hz, const float *psd,
                                 uint16_t n_freq)
{
    hrv_fd_result_t r;
    r.vlf = band_power(freq_hz, psd, n_freq, HRV_CFG_VLF_LO, HRV_CFG_VLF_HI);
    r.lf = band_power(freq_hz, psd, n_freq, HRV_CFG_VLF_HI, HRV_CFG_LF_HI);
    r.hf = band_power(freq_hz, psd, n_freq, HRV_CFG_LF_HI, HRV_CFG_HF_HI);
    r.vhf = band_power(freq_hz, psd, n_freq, HRV_CFG_HF_HI, HRV_CFG_VHF_HI);

    float tp = 0.0f;
    if (!isnan(r.vlf)) tp += r.vlf;
    if (!isnan(r.lf)) tp += r.lf;
    if (!isnan(r.hf)) tp += r.hf;
    if (!isnan(r.vhf)) tp += r.vhf;
    r.total_power = tp;
    r.lf_hf = r.lf / r.hf;
    return r;
}

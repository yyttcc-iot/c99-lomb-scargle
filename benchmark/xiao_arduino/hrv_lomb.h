/*
 * hrv_lomb.h — generalized (floating-mean) Lomb-Scargle periodogram
 * for unevenly sampled inter-beat interval series.
 *
 * The estimator matches astropy.timeseries.LombScargle with
 * center_data=True, fit_mean=True and normalization="psd" — the exact
 * configuration used by NeuroKit2's hrv_frequency(psd_method="lomb").
 * Input requires no resampling or interpolation.
 *
 * Complexity: O(n_ibi * n_freq) time, O(1) extra memory.
 */
#ifndef HRV_LOMB_H
#define HRV_LOMB_H

#include <stdint.h>

#include "hrv_config.h"

#ifdef __cplusplus
extern "C" {
#endif

/*
 * Compute the Lomb-Scargle PSD of y (NN intervals, ms) sampled at
 * times t_s (seconds, any epoch) on the caller-supplied frequency
 * grid freq_hz (Hz, ascending). Writes n_freq values to psd_out
 * (units: ms^2, astropy "psd" normalization).
 */
void hrv_lomb_psd(const float *t_s, const float *y, uint16_t n,
                  const float *freq_hz, float *psd_out, uint16_t n_freq);

/*
 * Build the frequency grid used by NeuroKit2/astropy autopower for a
 * window of n beats spanning `baseline_s` seconds, truncated at
 * max_freq_hz:
 *     f_k = f_min + k / (5 * baseline),  f_k <= max_freq_hz
 * Returns the number of grid points written (<= max_out).
 * f_min should follow NeuroKit2's default rule
 *     f_min = 2 * median(diff(t)) / (n / 2)
 * which the caller computes (see hrv_lomb_default_fmin for a helper).
 */
uint16_t hrv_lomb_autofreq(float f_min_hz, float baseline_s,
                           float max_freq_hz, float *freq_out,
                           uint16_t max_out);

/*
 * NeuroKit2's default minimum frequency: 2*median(dt)/(n/2).
 * Uses insertion sort on a caller-provided scratch buffer of size n-1
 * (scratch may alias nothing); O(n^2) worst case — intended for
 * window-sized inputs, not whole recordings.
 */
float hrv_lomb_default_fmin(const float *t_s, uint16_t n, float *scratch);

#ifdef __cplusplus
}
#endif

#endif /* HRV_LOMB_H */

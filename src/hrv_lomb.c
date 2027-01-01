#include "hrv_lomb.h"

#include <math.h>

#if HRV_LOMB_TRIG_TABLE
#include "hrv_sintab.h"
#endif

#ifndef HRV_LOMB_TWO_PI
#define HRV_LOMB_TWO_PI 6.283185307179586f
#endif

void hrv_lomb_psd(const float *t_s, const float *y, uint16_t n,
                  const float *freq_hz, float *psd_out, uint16_t n_freq)
{
    if (n < 2) {
        for (uint16_t k = 0; k < n_freq; k++) {
            psd_out[k] = 0.0f;
        }
        return;
    }

    /* Center the data (astropy center_data=True). The floating-mean
     * model makes the estimator shift-invariant in time, so t is
     * referenced to t[0] to keep w*t small for float32 range
     * reduction. */
    float ymean = 0.0f;
    for (uint16_t i = 0; i < n; i++) {
        ymean += y[i];
    }
    ymean /= (float)n;
    const float t0 = t_s[0];
    const float fn = (float)n;

    for (uint16_t k = 0; k < n_freq; k++) {
        float S = 0.0f, C = 0.0f;     /* sums of sin, cos            */
        float S2 = 0.0f, C2 = 0.0f;   /* sums of sin(2wt), cos(2wt)  */
        float YS = 0.0f, YC = 0.0f;   /* sums of y*sin, y*cos        */
#if HRV_LOMB_TRIG_TABLE
        const float f_cyc = freq_hz[k]; /* phase advances in cycles */
#else
        const float w = HRV_LOMB_TWO_PI * freq_hz[k];
#endif

        for (uint16_t i = 0; i < n; i++) {
#if HRV_LOMB_TRIG_TABLE
            float p = f_cyc * (t_s[i] - t0);
            p -= floorf(p); /* wrap to [0,1) cycle */
            const float x = p * (float)HRV_SINTAB_SIZE;
            const uint16_t i0 = (uint16_t)x;
            const float fr = x - (float)i0;
            const float s =
                hrv_sintab[i0] + fr * (hrv_sintab[i0 + 1] - hrv_sintab[i0]);
            const uint16_t j0 = (uint16_t)((i0 + HRV_SINTAB_SIZE / 4) &
                                           (HRV_SINTAB_SIZE - 1));
            const float c =
                hrv_sintab[j0] + fr * (hrv_sintab[j0 + 1] - hrv_sintab[j0]);
#else
            const float wt = w * (t_s[i] - t0);
            const float s = HRV_SINF(wt);
            const float c = HRV_COSF(wt);
#endif
            const float yi = y[i] - ymean;
            S += s;
            C += c;
            S2 += 2.0f * s * c;
            C2 += c * c - s * s;
            YS += yi * s;
            YC += yi * c;
        }

        /* Floating-mean tau (Zechmeister & Kurster 2009, as in
         * astropy fit_mean=True). */
        const float num = S2 - 2.0f * S * C / fn;
        const float den = C2 - (C * C - S * S) / fn;
        const float wtau = 0.5f * atan2f(num, den);
        const float ct = cosf(wtau);
        const float st = sinf(wtau);
        const float cos2wtau = ct * ct - st * st;
        const float sin2wtau = 2.0f * ct * st;

        /* Rotated sums, computed algebraically from the single pass. */
        const float YCt = YC * ct + YS * st;
        const float YSt = YS * ct - YC * st;
        const float sum_ct = C * ct + S * st;
        const float sum_st = S * ct - C * st;
        float CCt = 0.5f * (fn + C2 * cos2wtau + S2 * sin2wtau);
        float SSt = 0.5f * (fn - C2 * cos2wtau - S2 * sin2wtau);
        CCt -= sum_ct * sum_ct / fn; /* fit_mean corrections */
        SSt -= sum_st * sum_st / fn;

        float p = 0.0f;
        if (CCt > 0.0f) {
            p += YCt * YCt / CCt;
        }
        if (SSt > 0.0f) {
            p += YSt * YSt / SSt;
        }
        psd_out[k] = 0.5f * p; /* astropy normalization="psd" */
    }
}

uint16_t hrv_lomb_autofreq(float f_min_hz, float baseline_s,
                           float max_freq_hz, float *freq_out,
                           uint16_t max_out)
{
    const float df = 1.0f / (5.0f * baseline_s); /* samples_per_peak=5 */
    const float fmax = max_freq_hz * (1.0f + 1e-6f);
    uint16_t k = 0;
    while (k < max_out) {
        float f = f_min_hz + df * (float)k;
        if (f > fmax) {
            break;
        }
        freq_out[k++] = f;
    }
    return k;
}

float hrv_lomb_default_fmin(const float *t_s, uint16_t n, float *scratch)
{
    if (n < 2) {
        return 0.0f;
    }
    const uint16_t m = (uint16_t)(n - 1);
    for (uint16_t i = 0; i < m; i++) {
        /* insertion sort of successive time differences */
        float v = t_s[i + 1] - t_s[i];
        uint16_t j = i;
        while (j > 0 && scratch[j - 1] > v) {
            scratch[j] = scratch[j - 1];
            j--;
        }
        scratch[j] = v;
    }
    float median;
    if (m % 2 == 1) {
        median = scratch[m / 2];
    } else {
        median = 0.5f * (scratch[m / 2 - 1] + scratch[m / 2]);
    }
    return (2.0f * median) / ((float)n / 2.0f);
}

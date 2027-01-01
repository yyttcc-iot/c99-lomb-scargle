/* Unit tests: Lomb-Scargle PSD + band integration vs NeuroKit2
 * goldens (scripts/02_gen_goldens.py; astropy GLS, float64). */
#include <math.h>
#include <stdio.h>

#include "hrv_fd.h"
#include "hrv_lomb.h"

#define N 333
#define NF_MAX 1024
#define PI 3.141592653589793

static int failures = 0;

static void check_close(const char *name, double got, double want,
                        double rel_tol)
{
    double rel = fabs(got - want) / fabs(want);
    if (rel > rel_tol) {
        printf("FAIL %s: got %.9f want %.9f (rel %.2e)\n", name, got, want,
               rel);
        failures++;
    } else {
        printf("ok   %s: %.6f (rel %.2e)\n", name, got, rel);
    }
}

int main(void)
{
    static float t[N], y[N], scratch[N];
    static float freqs[NF_MAX], psd[NF_MAX];

    for (int i = 0; i < N; i++) {
        double ti = 0.9 * i + 0.05 * sin(3.0 * i);
        t[i] = (float)ti;
        y[i] = (float)(800.0 + 50.0 * sin(2 * PI * 0.1 * ti) +
                       20.0 * sin(2 * PI * 0.3 * ti));
    }

    float fmin = hrv_lomb_default_fmin(t, N, scratch);
    check_close("fmin", fmin, 0.010805580, 1e-4);

    float baseline = t[N - 1] - t[0];
    uint16_t nf = hrv_lomb_autofreq(fmin, baseline, 0.5f, freqs, NF_MAX);
    if (nf != 731) {
        printf("FAIL nf: got %u want 731\n", nf);
        failures++;
    } else {
        printf("ok   nf = %u\n", nf);
    }

    hrv_lomb_psd(t, y, N, freqs, psd, nf);

    /* spectral peak must sit at the strongest injected tone (0.1 Hz) */
    int kmax = 0;
    for (int k = 1; k < nf; k++) {
        if (psd[k] > psd[kmax]) {
            kmax = k;
        }
    }
    if (fabsf(freqs[kmax] - 0.1f) > 0.005f) {
        printf("FAIL peak at %.4f Hz (want 0.1)\n", freqs[kmax]);
        failures++;
    } else {
        printf("ok   peak at %.4f Hz\n", freqs[kmax]);
    }

    hrv_fd_result_t r = hrv_fd_integrate(freqs, psd, nf);
    /* goldens: NK hrv_frequency lomb, interpolation_rate=None */
    check_close("VLF", r.vlf, 1.633748, 5e-3);
    check_close("LF", r.lf, 691.627128, 5e-3);
    check_close("HF", r.hf, 113.208629, 5e-3);
    check_close("LFHF", r.lf_hf, 6.109314605, 5e-3);

    if (failures) {
        printf("%d FAILURES\n", failures);
        return 1;
    }
    printf("all lomb tests passed\n");
    return 0;
}

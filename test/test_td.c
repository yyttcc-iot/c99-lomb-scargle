/* Unit tests: streaming time-domain metrics. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

#include "hrv_td.h"

static int failures = 0;

static void check_close(const char *name, double got, double want,
                        double rel_tol)
{
    double denom = fabs(want) > 1e-12 ? fabs(want) : 1.0;
    double rel = fabs(got - want) / denom;
    if (rel > rel_tol || isnan(got) != isnan(want)) {
        printf("FAIL %s: got %.9f want %.9f (rel %.2e)\n", name, got, want,
               rel);
        failures++;
    } else {
        printf("ok   %s: %.6f (rel %.2e)\n", name, got, rel);
    }
}

/* Hand-computed small sample. */
static void test_hand(void)
{
    const float nn[] = {800.0f, 810.0f, 790.0f, 820.0f, 805.0f};
    hrv_td_ctx_t c;
    hrv_td_init(&c);
    for (int i = 0; i < 5; i++) {
        hrv_td_push(&c, nn[i]);
    }
    hrv_td_result_t r = hrv_td_result(&c);
    check_close("hand.mean", r.mean_nn, 805.0, 1e-6);
    check_close("hand.sdnn", r.sdnn, sqrt(125.0), 1e-5); /* ddof=1 */
    check_close("hand.rmssd", r.rmssd, sqrt(406.25), 1e-5);
    check_close("hand.pnn50", r.pnn, 0.0, 1e-9);
}

/* pNN50 counting incl. NeuroKit2 denominator (pairs + 1). */
static void test_pnn(void)
{
    const float nn[] = {800.0f, 860.0f, 800.0f, 851.0f, 800.0f};
    hrv_td_ctx_t c;
    hrv_td_init(&c);
    for (int i = 0; i < 5; i++) {
        hrv_td_push(&c, nn[i]);
    }
    hrv_td_result_t r = hrv_td_result(&c);
    check_close("pnn.pnn50", r.pnn, 100.0 * 4.0 / 5.0, 1e-6);
}

/* hrv_td_break: diffs across a discontinuity are skipped. */
static void test_break(void)
{
    hrv_td_ctx_t c;
    hrv_td_init(&c);
    hrv_td_push(&c, 800.0f);
    hrv_td_push(&c, 810.0f);
    hrv_td_break(&c);
    hrv_td_push(&c, 900.0f);
    hrv_td_push(&c, 910.0f);
    hrv_td_result_t r = hrv_td_result(&c);
    check_close("break.mean", r.mean_nn, 855.0, 1e-6);
    check_close("break.rmssd", r.rmssd, 10.0, 1e-5);
    if (r.n != 4) {
        printf("FAIL break.n: %u\n", r.n);
        failures++;
    }
}

/* 100K-beat stress test: float32 streaming vs double two-pass. */
static void test_stress(void)
{
    enum { N = 100000 };
    static double nn[N];
    unsigned long long seed = 0x243F6A8885A308D3ull; /* LCG */
    for (int i = 0; i < N; i++) {
        seed = seed * 6364136223846793005ull + 1442695040888963407ull;
        double u = (double)(seed >> 11) / 9007199254740992.0;
        nn[i] = 600.0 + 500.0 * u;
    }
    /* double reference, two-pass */
    double mean = 0.0;
    for (int i = 0; i < N; i++) {
        mean += nn[i];
    }
    mean /= N;
    double ss = 0.0, ssd = 0.0;
    long nn50 = 0;
    for (int i = 0; i < N; i++) {
        ss += (nn[i] - mean) * (nn[i] - mean);
        if (i > 0) {
            double d = nn[i] - nn[i - 1];
            ssd += d * d;
            if (fabs(d) > 50.0) {
                nn50++;
            }
        }
    }
    double sdnn = sqrt(ss / (N - 1));
    double rmssd = sqrt(ssd / (N - 1));
    double pnn50 = 100.0 * (double)nn50 / (double)N;

    hrv_td_ctx_t c;
    hrv_td_init(&c);
    for (int i = 0; i < N; i++) {
        hrv_td_push(&c, (float)nn[i]);
    }
    hrv_td_result_t r = hrv_td_result(&c);
    check_close("stress.mean", r.mean_nn, mean, 1e-5);
    check_close("stress.sdnn", r.sdnn, sdnn, 1e-4);
    check_close("stress.rmssd", r.rmssd, rmssd, 1e-4);
    check_close("stress.pnn50", r.pnn, pnn50, 1e-4);
}

int main(void)
{
    test_hand();
    test_pnn();
    test_break();
    test_stress();
    if (failures) {
        printf("%d FAILURES\n", failures);
        return 1;
    }
    printf("all td tests passed\n");
    return 0;
}

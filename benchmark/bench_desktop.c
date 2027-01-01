/*
 * Desktop micro-benchmark: wall-clock timing of the operations that
 * are cycle-counted on the nRF52840 (see benchmark/nrf52840/). Used
 * for sanity-checking, not for the paper's MCU numbers.
 */
#include <math.h>
#include <stdio.h>
#include <time.h>

#include "hrv_fd.h"
#include "hrv_lomb.h"
#include "hrv_sdann.h"
#include "hrv_td.h"

#define N_IBI 300
#define N_FREQ 128
#define REPS_TD 1000000
#define REPS_LOMB 100

static double now_s(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + 1e-9 * (double)ts.tv_nsec;
}

int main(void)
{
    static float t[N_IBI], y[N_IBI], freqs[N_FREQ], psd[N_FREQ];
    for (int i = 0; i < N_IBI; i++) {
        double ti = 0.9 * i;
        t[i] = (float)ti;
        y[i] = (float)(900.0 + 40.0 * sin(2 * 3.14159265 * 0.1 * ti));
    }
    for (int k = 0; k < N_FREQ; k++) {
        freqs[k] = 0.0033f + (float)k * (0.5f - 0.0033f) / (N_FREQ - 1);
    }

    /* time-domain push */
    hrv_td_ctx_t td;
    hrv_td_init(&td);
    double t0 = now_s();
    for (int i = 0; i < REPS_TD; i++) {
        hrv_td_push(&td, y[i % N_IBI]);
    }
    double dt_td = (now_s() - t0) / REPS_TD;

    /* sdann push */
    hrv_sdann_ctx_t sd;
    hrv_sdann_init(&sd);
    t0 = now_s();
    float tt = 0.0f;
    for (int i = 0; i < REPS_TD; i++) {
        tt += 0.9f;
        hrv_sdann_push(&sd, y[i % N_IBI], tt);
    }
    double dt_sd = (now_s() - t0) / REPS_TD;

    /* lomb 300 x 128 */
    t0 = now_s();
    for (int r = 0; r < REPS_LOMB; r++) {
        hrv_lomb_psd(t, y, N_IBI, freqs, psd, N_FREQ);
    }
    double dt_lomb = (now_s() - t0) / REPS_LOMB;

    /* band integration */
    t0 = now_s();
    volatile float sink = 0.0f;
    for (int r = 0; r < REPS_TD; r++) {
        hrv_fd_result_t fr = hrv_fd_integrate(freqs, psd, N_FREQ);
        sink += fr.lf;
    }
    double dt_fd = (now_s() - t0) / REPS_TD;
    (void)sink;

    printf("hrv_td_push          : %8.1f ns/beat\n", dt_td * 1e9);
    printf("hrv_sdann_push       : %8.1f ns/beat\n", dt_sd * 1e9);
    printf("hrv_lomb_psd 300x128 : %8.3f ms\n", dt_lomb * 1e3);
    printf("hrv_fd_integrate 128 : %8.1f ns\n", dt_fd * 1e9);
    return 0;
}

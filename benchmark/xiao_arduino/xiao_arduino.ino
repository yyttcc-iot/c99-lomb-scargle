/*
 * DWT cycle-count benchmark of the HRV library on the Seeed XIAO
 * nRF52840 (Plus), Cortex-M4F @ 64 MHz, Arduino (Adafruit nRF52) core.
 *
 * The hrv_*.c / *.h files in this folder are COPIES of ../../src and
 * ../../include (Arduino sketches cannot reference sources outside
 * the sketch folder) — regenerate with:
 *     cp ../../include/*.h ../../src/*.c .
 *
 * Output: integer-only report every 5 s. Each measured operation is
 * run 5 times and the MINIMUM cycle count is reported, which filters
 * out USB/RTOS interrupt inflation. CHK_* lines are float results
 * x1000 for cross-checking numerical agreement with the desktop build
 * (benchmark/bench_desktop.c uses the same synthetic window).
 */
#include <Arduino.h>
#include <Adafruit_TinyUSB.h> /* required for Serial (USB CDC) on this core */

#include "hrv_fd.h"
#include "hrv_lomb.h"
#include "hrv_sdann.h"
#include "hrv_td.h"

#define N_IBI 300
#define N_FREQ 128
#define TRIALS 5

static float t_s[N_IBI], nn[N_IBI];
static float freqs[N_FREQ], psd[N_FREQ];

static void dwt_init(void)
{
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
}

static inline uint32_t cyc(void) { return DWT->CYCCNT; }

static uint32_t best_u32(const uint32_t *v, int n)
{
    uint32_t b = v[0];
    for (int i = 1; i < n; i++) {
        if (v[i] < b) b = v[i];
    }
    return b;
}

void setup()
{
    Serial.begin(115200);
    uint32_t t0 = millis();
    while (!Serial && millis() - t0 < 8000) { delay(10); }
    dwt_init();

    /* same synthetic window as benchmark/bench_desktop.c */
    for (int i = 0; i < N_IBI; i++) {
        double ti = 0.9 * i;
        t_s[i] = (float)ti;
        nn[i] = (float)(900.0 + 40.0 * sin(2.0 * 3.14159265358979 * 0.1 * ti));
    }
    for (int k = 0; k < N_FREQ; k++) {
        freqs[k] = 0.0033f + (float)k * (0.5f - 0.0033f) / (float)(N_FREQ - 1);
    }
}

void loop()
{
    uint32_t trial[TRIALS];
    uint32_t c0;

    Serial.println("HRV_BENCH_BEGIN");
    Serial.print("CPU_HZ 64000000\n");

    /* ---- time-domain push x300 ---- */
    hrv_td_ctx_t td;
    for (int r = 0; r < TRIALS; r++) {
        hrv_td_init(&td);
        c0 = cyc();
        for (int i = 0; i < N_IBI; i++) hrv_td_push(&td, nn[i]);
        trial[r] = cyc() - c0;
    }
    Serial.print("TD_PUSH300 "); Serial.println(best_u32(trial, TRIALS));

    for (int r = 0; r < TRIALS; r++) {
        c0 = cyc();
        volatile hrv_td_result_t tr = hrv_td_result(&td);
        trial[r] = cyc() - c0;
        (void)tr;
    }
    Serial.print("TD_RESULT "); Serial.println(best_u32(trial, TRIALS));
    hrv_td_result_t tr = hrv_td_result(&td);

    /* ---- sdann push x300 ---- */
    hrv_sdann_ctx_t sd;
    for (int r = 0; r < TRIALS; r++) {
        hrv_sdann_init(&sd);
        c0 = cyc();
        for (int i = 0; i < N_IBI; i++) hrv_sdann_push(&sd, nn[i], t_s[i]);
        trial[r] = cyc() - c0;
    }
    Serial.print("SDANN_PUSH300 "); Serial.println(best_u32(trial, TRIALS));

    /* ---- isolated segment close (push crossing 5-min boundary) ---- */
    for (int r = 0; r < TRIALS; r++) {
        hrv_sdann_init(&sd);
        for (int i = 0; i < N_IBI; i++) hrv_sdann_push(&sd, nn[i], t_s[i]);
        c0 = cyc();
        hrv_sdann_push(&sd, 900.0f, t_s[N_IBI - 1] + 400.0f);
        trial[r] = cyc() - c0;
    }
    Serial.print("SDANN_CLOSE "); Serial.println(best_u32(trial, TRIALS));

    /* ---- Lomb-Scargle 300 x 128 ---- */
    for (int r = 0; r < TRIALS; r++) {
        c0 = cyc();
        hrv_lomb_psd(t_s, nn, N_IBI, freqs, psd, N_FREQ);
        trial[r] = cyc() - c0;
    }
    Serial.print("LOMB_300x128 "); Serial.println(best_u32(trial, TRIALS));

    /* ---- band integration ---- */
    hrv_fd_result_t fr;
    for (int r = 0; r < TRIALS; r++) {
        c0 = cyc();
        fr = hrv_fd_integrate(freqs, psd, N_FREQ);
        trial[r] = cyc() - c0;
    }
    Serial.print("FD_INT128 "); Serial.println(best_u32(trial, TRIALS));
    /* ---- numerical cross-check values (x1000, rounded) ---- */
    Serial.print("CHK_MEAN_X1000 ");  Serial.println((long)(tr.mean_nn * 1000.0f));
    Serial.print("CHK_SDNN_X1000 ");  Serial.println((long)(tr.sdnn * 1000.0f));
    Serial.print("CHK_RMSSD_X1000 "); Serial.println((long)(tr.rmssd * 1000.0f));
    Serial.print("CHK_LF_X1000 ");    Serial.println((long)(fr.lf * 1000.0f));
    Serial.print("CHK_HF_X1000 ");    Serial.println((long)(fr.hf * 1000.0f));
    Serial.println("HRV_BENCH_END");

    delay(5000);
}

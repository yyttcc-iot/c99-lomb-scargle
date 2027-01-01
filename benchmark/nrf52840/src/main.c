/*
 * nRF52840 (Cortex-M4F, 64 MHz) cycle-count benchmark for the HRV
 * library, using the DWT cycle counter.
 *
 * Board: Seeed XIAO nRF52840 (zephyr board: xiao_ble/nrf52840)
 * Build: west build -b xiao_ble/nrf52840 benchmark/nrf52840
 * Output on the USB/UART console, one line per measurement.
 *
 * Energy per operation is estimated as
 *   E = cycles / 64 MHz * I_active * V
 * with I_active and V taken from the nRF52840 datasheet for the
 * chosen regulator/voltage configuration.
 */
#include <zephyr/kernel.h>
#include <zephyr/sys/printk.h>
#include <cmsis_core.h>

#include <math.h>

#include "hrv_fd.h"
#include "hrv_lomb.h"
#include "hrv_sdann.h"
#include "hrv_td.h"

#define N_IBI 300
#define N_FREQ 128
#define CPU_HZ 64000000.0

static float t_s[N_IBI], nn[N_IBI];
static float freqs[N_FREQ], psd[N_FREQ];

static void dwt_init(void)
{
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
}

static inline uint32_t cyc(void)
{
    return DWT->CYCCNT;
}

static void report(const char *name, uint32_t cycles, double per)
{
    double us = (double)cycles / CPU_HZ * 1e6;
    printk("%-28s %10u cycles  %10.2f us", name, cycles, us);
    if (per > 1.0) {
        printk("   (%.1f cycles/op over %.0f ops)",
               (double)cycles / per, per);
    }
    printk("\n");
}

int main(void)
{
    dwt_init();
    printk("hrv_lib benchmark, nRF52840 @ 64 MHz\n");

    /* synthetic 5-min window: 300 beats, ~0.9 s apart, LF+HF tones */
    double cum = 0.0;
    for (int i = 0; i < N_IBI; i++) {
        double rr = 0.9 + 0.04 * sin(2.0 * 3.14159265358979 * 0.1 * cum) +
                    0.03 * sin(2.0 * 3.14159265358979 * 0.25 * cum);
        cum += rr;
        t_s[i] = (float)cum;
        nn[i] = (float)(rr * 1000.0);
    }

    /* ---- time-domain push, amortized over the window ---- */
    hrv_td_ctx_t td;
    hrv_td_init(&td);
    uint32_t c0 = cyc();
    for (int i = 0; i < N_IBI; i++) {
        hrv_td_push(&td, nn[i]);
    }
    report("hrv_td_push (x300)", cyc() - c0, N_IBI);

    c0 = cyc();
    volatile hrv_td_result_t tr = hrv_td_result(&td);
    report("hrv_td_result", cyc() - c0, 1);
    (void)tr;

    /* ---- sdann push, amortized; includes one segment close ---- */
    hrv_sdann_ctx_t sd;
    hrv_sdann_init(&sd);
    c0 = cyc();
    for (int i = 0; i < N_IBI; i++) {
        hrv_sdann_push(&sd, nn[i], t_s[i]);
    }
    report("hrv_sdann_push (x300)", cyc() - c0, N_IBI);

    /* isolated segment close: push one beat far in the future */
    c0 = cyc();
    hrv_sdann_push(&sd, 900.0f, t_s[N_IBI - 1] + 400.0f);
    report("hrv_sdann segment close", cyc() - c0, 1);

    /* ---- Lomb-Scargle, 300 IBI x 128 freqs ---- */
    float fmin = 0.0033f;
    float df = (0.5f - fmin) / (float)(N_FREQ - 1);
    for (int k = 0; k < N_FREQ; k++) {
        freqs[k] = fmin + df * (float)k;
    }
    c0 = cyc();
    hrv_lomb_psd(t_s, nn, N_IBI, freqs, psd, N_FREQ);
    report("hrv_lomb_psd 300x128", cyc() - c0, (double)N_IBI * N_FREQ);

    /* ---- band integration ---- */
    c0 = cyc();
    volatile hrv_fd_result_t fr = hrv_fd_integrate(freqs, psd, N_FREQ);
    report("hrv_fd_integrate 128", cyc() - c0, 1);
    (void)fr;

    printk("done\n");
    return 0;
}

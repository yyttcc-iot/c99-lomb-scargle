/*
 * hrv_ref — desktop reference harness for validation against NeuroKit2.
 *
 * Usage:
 *   hrv_ref td <nn_csv>
 *       Stream the whole recording through the time-domain and SDANN
 *       accumulators. Prints one CSV row.
 *   hrv_ref fd <nn_csv> <win_len_s> <stride_s>
 *       Lomb-Scargle band powers for consecutive windows. One CSV row
 *       per valid window.
 *   hrv_ref psd <nn_csv> <win_len_s> <win_start_s>
 *       Dump the full Lomb-Scargle spectrum (freq_hz,psd) for the
 *       single window starting at win_start_s.
 *
 * Input CSV: header line, then "t_sec,nn_ms" rows (t = time of the
 * beat ending the interval). Window/selection logic runs in double;
 * only the library inputs are float32, mirroring an MCU front-end.
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "hrv_fd.h"
#include "hrv_lomb.h"
#include "hrv_sdann.h"
#include "hrv_td.h"

#define MAX_IBI 200000
#define MAX_WIN 4096
#define MAX_FREQ 4096

/* NeuroKit2 _intervals_successive threshold (ms). */
#define SUCC_THRESH_MS 10.0

static double g_t[MAX_IBI];
static double g_nn[MAX_IBI];

static long load_csv(const char *path)
{
    FILE *fp = fopen(path, "r");
    if (!fp) {
        fprintf(stderr, "cannot open %s\n", path);
        return -1;
    }
    char line[256];
    long n = 0;
    if (!fgets(line, sizeof(line), fp)) { /* header */
        fclose(fp);
        return -1;
    }
    while (fgets(line, sizeof(line), fp) && n < MAX_IBI) {
        double t, nn;
        if (sscanf(line, "%lf,%lf", &t, &nn) == 2) {
            g_t[n] = t;
            g_nn[n] = nn;
            n++;
        }
    }
    fclose(fp);
    return n;
}

static int run_td(const char *path)
{
    long n = load_csv(path);
    if (n <= 0) {
        return 1;
    }
    hrv_td_ctx_t td;
    hrv_sdann_ctx_t sd;
    hrv_td_init(&td);
    hrv_sdann_init(&sd);

    /* NeuroKit2's hrv_time() segments SDANN/SDNNI on the cumulative
     * sum of the NN intervals (it ignores RRI_Time); feed the same
     * time axis for an apples-to-apples comparison. The library
     * equally accepts true beat timestamps here. */
    double cum_s = 0.0;
    for (long i = 0; i < n; i++) {
        if (i > 0) {
            double gap = (g_t[i] - g_t[i - 1]) * 1000.0 - g_nn[i];
            if (fabs(gap) > SUCC_THRESH_MS) {
                hrv_td_break(&td);
            }
        }
        cum_s += g_nn[i] / 1000.0;
        hrv_td_push(&td, (float)g_nn[i]);
        hrv_sdann_push(&sd, (float)g_nn[i], (float)cum_s);
    }
    hrv_td_result_t r = hrv_td_result(&td);
    hrv_sdann_result_t s = hrv_sdann_result(&sd);
    printf("n,mean_nn,sdnn,rmssd,pnn50,sdann,sdnni,n_segments\n");
    printf("%u,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%u\n", r.n, r.mean_nn, r.sdnn,
           r.rmssd, r.pnn, s.sdann, s.sdnn_index, s.n_segments);
    return 0;
}

static int run_fd(const char *path, double win_len, double stride)
{
    long n = load_csv(path);
    if (n <= 0) {
        return 1;
    }
    static float wt[MAX_WIN], wnn[MAX_WIN], scratch[MAX_WIN];
    static float freqs[MAX_FREQ], psd[MAX_FREQ];

    printf("win_start,n,fmin,nf,vlf,lf,hf,vhf,tp,lfhf\n");
    double t_first = g_t[0], t_last = g_t[n - 1];
    long i0 = 0;
    for (long k = 0;; k++) {
        double start = t_first + (double)k * stride;
        if (start + win_len > t_last + 1e-9) {
            break;
        }
        while (i0 < n && g_t[i0] < start) {
            i0++;
        }
        long i1 = i0;
        while (i1 < n && g_t[i1] < start + win_len) {
            i1++;
        }
        long m = i1 - i0;
        if (m < 64 || m > MAX_WIN) {
            continue;
        }
        if (g_t[i1 - 1] - g_t[i0] < 0.8 * win_len) {
            continue; /* too much missing data in window */
        }
        for (long j = 0; j < m; j++) {
            wt[j] = (float)g_t[i0 + j];
            wnn[j] = (float)g_nn[i0 + j];
        }
        float fmin = hrv_lomb_default_fmin(wt, (uint16_t)m, scratch);
        float baseline = wt[m - 1] - wt[0];
        uint16_t nf = hrv_lomb_autofreq(fmin, baseline, HRV_CFG_VHF_HI,
                                        freqs, MAX_FREQ);
        hrv_lomb_psd(wt, wnn, (uint16_t)m, freqs, psd, nf);
        hrv_fd_result_t r = hrv_fd_integrate(freqs, psd, nf);
        printf("%.6f,%ld,%.9f,%u,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f\n", start, m,
               fmin, nf, r.vlf, r.lf, r.hf, r.vhf, r.total_power, r.lf_hf);
    }
    return 0;
}

static int run_psd(const char *path, double win_len, double win_start)
{
    long n = load_csv(path);
    if (n <= 0) {
        return 1;
    }
    static float wt[MAX_WIN], wnn[MAX_WIN], scratch[MAX_WIN];
    static float freqs[MAX_FREQ], psd[MAX_FREQ];

    long i0 = 0;
    while (i0 < n && g_t[i0] < win_start) {
        i0++;
    }
    long i1 = i0;
    while (i1 < n && g_t[i1] < win_start + win_len) {
        i1++;
    }
    long m = i1 - i0;
    if (m < 64 || m > MAX_WIN) {
        fprintf(stderr, "window has %ld beats (need 64..%d)\n", m, MAX_WIN);
        return 1;
    }
    for (long j = 0; j < m; j++) {
        wt[j] = (float)g_t[i0 + j];
        wnn[j] = (float)g_nn[i0 + j];
    }
    float fmin = hrv_lomb_default_fmin(wt, (uint16_t)m, scratch);
    float baseline = wt[m - 1] - wt[0];
    uint16_t nf = hrv_lomb_autofreq(fmin, baseline, HRV_CFG_VHF_HI,
                                    freqs, MAX_FREQ);
    hrv_lomb_psd(wt, wnn, (uint16_t)m, freqs, psd, nf);
    printf("freq_hz,psd\n");
    for (uint16_t j = 0; j < nf; j++) {
        printf("%.9f,%.9g\n", freqs[j], psd[j]);
    }
    return 0;
}

int main(int argc, char **argv)
{
    if (argc >= 3 && strcmp(argv[1], "td") == 0) {
        return run_td(argv[2]);
    }
    if (argc >= 5 && strcmp(argv[1], "fd") == 0) {
        return run_fd(argv[2], atof(argv[3]), atof(argv[4]));
    }
    if (argc >= 5 && strcmp(argv[1], "psd") == 0) {
        return run_psd(argv[2], atof(argv[3]), atof(argv[4]));
    }
    fprintf(stderr,
            "usage: hrv_ref td <nn_csv>\n"
            "       hrv_ref fd <nn_csv> <win_len_s> <stride_s>\n"
            "       hrv_ref psd <nn_csv> <win_len_s> <win_start_s>\n");
    return 2;
}

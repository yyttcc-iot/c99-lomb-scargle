/*
 * hrv_sdann.h — streaming SDANN and SDNN index over fixed-length
 * segments (default 5 min), O(1) memory and time per beat.
 *
 * SDANN  = SD (ddof=1) of the per-segment mean NN
 * SDNNI  = mean of the per-segment SD (ddof=1) of NN
 *
 * Segmentation matches NeuroKit2 _sdann()/_sdnni(): the elapsed-time
 * axis is c_k = (t_k - t_0)*1000 + nn_0 (ms); segment i covers
 * [i*W, (i+1)*W); the last interval falling inside each segment is
 * excluded from that segment (NeuroKit2 slice semantics); the number
 * of segments is round(c_last / W); results are NAN when fewer than
 * 3 segments are available.
 *
 * Both statistics are accumulated across segments with Welford
 * updates, so no per-segment history is stored.
 */
#ifndef HRV_SDANN_H
#define HRV_SDANN_H

#include <stdbool.h>
#include <stdint.h>

#include "hrv_config.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    /* time reference */
    bool have_first;
    float t0_s;           /* time of first beat (s) */
    float nn0_ms;         /* first NN interval (ms) */

    /* one-interval delay line (the last interval of each segment is
     * dropped, so interval k is committed only when k+1 arrives) */
    bool have_pending;
    float pend_nn;        /* pending NN (ms) */
    float pend_c;         /* pending elapsed time (ms) */
    uint32_t pend_seg;    /* segment index of pending interval */

    /* current open segment accumulators (Welford) */
    uint32_t seg_idx;
    uint32_t seg_n;
    float seg_mean;
    float seg_var;        /* population variance, running form */

    /* across-segment accumulators */
    uint32_t n_seg_mean;  /* segments contributing a mean (n>=1) */
    float mean_of_means;
    float var_of_means;   /* population variance of segment means */
    uint32_t n_seg_sd;    /* segments contributing an SD (n>=2) */
    float mean_of_sds;
} hrv_sdann_ctx_t;

typedef struct {
    uint32_t n_segments;  /* segments included in SDANN */
    float sdann;          /* ms; NAN if < 3 segments */
    float sdnn_index;     /* ms; NAN if < 3 segments */
} hrv_sdann_result_t;

void hrv_sdann_init(hrv_sdann_ctx_t *ctx);

/* Feed one NN interval ending at absolute beat time t_s (seconds,
 * any epoch). O(1). */
void hrv_sdann_push(hrv_sdann_ctx_t *ctx, float nn_ms, float t_s);

/* Snapshot results, finalizing the currently open segment according
 * to the round(c_last/W) rule. Does not modify state. */
hrv_sdann_result_t hrv_sdann_result(const hrv_sdann_ctx_t *ctx);

#ifdef __cplusplus
}
#endif

#endif /* HRV_SDANN_H */

/*
 * hrv_td.h — streaming time-domain HRV metrics, O(1) memory and time
 * per beat.
 *
 * Metrics: MeanNN, SDNN, RMSSD, pNN50 (pNNx with configurable
 * threshold). All accumulators are kept in bounded-magnitude "running
 * mean" form (Welford) so float32 precision does not degrade with
 * recording length.
 *
 * Definitions match NeuroKit2 hrv_time():
 *   MeanNN = mean(NN)
 *   SDNN   = std(NN, ddof=1)
 *   RMSSD  = sqrt(mean(diff(NN)^2)), successive pairs only
 *   pNN50  = 100 * #(|diff(NN)| > 50 ms) / (#successive pairs + 1)
 */
#ifndef HRV_TD_H
#define HRV_TD_H

#include <stdbool.h>
#include <stdint.h>

#include "hrv_config.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint32_t n;            /* NN intervals seen */
    float mean;            /* running mean of NN (ms) */
    float var;             /* running population variance of NN (ms^2) */
    uint32_t n_pairs;      /* successive-pair count */
    float mean_sq_diff;    /* running mean of squared successive diffs */
    uint32_t nn_thresh;    /* pairs with |diff| > threshold */
    float prev_nn;         /* previous NN (ms) */
    bool have_prev;        /* false after init or hrv_td_break() */
} hrv_td_ctx_t;

typedef struct {
    uint32_t n;            /* NN intervals used */
    float mean_nn;         /* ms */
    float sdnn;            /* ms, sample SD (ddof=1); NAN if n < 2 */
    float rmssd;           /* ms; NAN if no successive pairs */
    float pnn;             /* percent; NAN if no successive pairs */
} hrv_td_result_t;

/* Reset all accumulators. */
void hrv_td_init(hrv_td_ctx_t *ctx);

/* Feed one NN interval (milliseconds). O(1). */
void hrv_td_push(hrv_td_ctx_t *ctx, float nn_ms);

/* Signal a discontinuity (missing/rejected beats): the next pushed
 * interval will not form a successive pair with the previous one.
 * MeanNN/SDNN are unaffected; RMSSD/pNN50 skip the broken pair. */
void hrv_td_break(hrv_td_ctx_t *ctx);

/* Snapshot current results. O(1), does not modify state. */
hrv_td_result_t hrv_td_result(const hrv_td_ctx_t *ctx);

#ifdef __cplusplus
}
#endif

#endif /* HRV_TD_H */

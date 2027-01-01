#include "hrv_sdann.h"

#include <math.h>
#include <string.h>

void hrv_sdann_init(hrv_sdann_ctx_t *ctx)
{
    memset(ctx, 0, sizeof(*ctx));
}

/* Fold the open segment's statistics into the across-segment
 * accumulators. */
static void close_segment(hrv_sdann_ctx_t *ctx)
{
    if (ctx->seg_n >= 1) {
        ctx->n_seg_mean++;
        float delta = ctx->seg_mean - ctx->mean_of_means;
        ctx->mean_of_means += delta / (float)ctx->n_seg_mean;
        float delta2 = ctx->seg_mean - ctx->mean_of_means;
        ctx->var_of_means +=
            (delta * delta2 - ctx->var_of_means) / (float)ctx->n_seg_mean;
    }
    if (ctx->seg_n >= 2) {
        float svar = ctx->seg_var * (float)ctx->seg_n / (float)(ctx->seg_n - 1);
        float sd = sqrtf(svar);
        ctx->n_seg_sd++;
        ctx->mean_of_sds += (sd - ctx->mean_of_sds) / (float)ctx->n_seg_sd;
    }
    ctx->seg_n = 0;
    ctx->seg_mean = 0.0f;
    ctx->seg_var = 0.0f;
}

static void commit_interval(hrv_sdann_ctx_t *ctx, float nn_ms, uint32_t seg)
{
    if (ctx->seg_n == 0) {
        ctx->seg_idx = seg;
    }
    ctx->seg_n++;
    float delta = nn_ms - ctx->seg_mean;
    ctx->seg_mean += delta / (float)ctx->seg_n;
    float delta2 = nn_ms - ctx->seg_mean;
    ctx->seg_var += (delta * delta2 - ctx->seg_var) / (float)ctx->seg_n;
}

void hrv_sdann_push(hrv_sdann_ctx_t *ctx, float nn_ms, float t_s)
{
    if (!ctx->have_first) {
        ctx->have_first = true;
        ctx->t0_s = t_s;
        ctx->nn0_ms = nn_ms;
    }
    float c = (t_s - ctx->t0_s) * 1000.0f + ctx->nn0_ms;
    uint32_t seg = (uint32_t)(c / HRV_CFG_SEGMENT_MS);

    if (ctx->have_pending) {
        if (seg == ctx->pend_seg) {
            commit_interval(ctx, ctx->pend_nn, ctx->pend_seg);
        } else {
            /* pending is the final interval of its segment: dropped
             * (NeuroKit2 slice semantics), segment closes. */
            close_segment(ctx);
        }
    }
    ctx->have_pending = true;
    ctx->pend_nn = nn_ms;
    ctx->pend_c = c;
    ctx->pend_seg = seg;
}

hrv_sdann_result_t hrv_sdann_result(const hrv_sdann_ctx_t *ctx)
{
    hrv_sdann_ctx_t fin = *ctx; /* finalize on a copy */
    hrv_sdann_result_t r = {0, NAN, NAN};

    if (!fin.have_pending) {
        return r;
    }
    uint32_t n_windows = (uint32_t)rintf(fin.pend_c / HRV_CFG_SEGMENT_MS);
    if (fin.pend_seg + 1 == n_windows) {
        /* final (possibly partial) segment counts; its last interval
         * (the pending one) is dropped as in every other segment. */
        close_segment(&fin);
    }
    r.n_segments = fin.n_seg_mean;
    if (n_windows < 3) {
        return r;
    }
    if (fin.n_seg_mean >= 2) {
        float svar = fin.var_of_means *
                     (float)fin.n_seg_mean / (float)(fin.n_seg_mean - 1);
        r.sdann = sqrtf(svar);
    }
    if (fin.n_seg_sd >= 1) {
        r.sdnn_index = fin.mean_of_sds;
    }
    return r;
}

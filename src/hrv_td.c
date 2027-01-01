#include "hrv_td.h"

#include <math.h>
#include <string.h>

void hrv_td_init(hrv_td_ctx_t *ctx)
{
    memset(ctx, 0, sizeof(*ctx));
}

void hrv_td_push(hrv_td_ctx_t *ctx, float nn_ms)
{
    /* Welford running mean / variance, bounded-magnitude form:
     * var_n = var_{n-1} + ((x - m_{n-1})(x - m_n) - var_{n-1}) / n */
    ctx->n++;
    float delta = nn_ms - ctx->mean;
    ctx->mean += delta / (float)ctx->n;
    float delta2 = nn_ms - ctx->mean;
    ctx->var += (delta * delta2 - ctx->var) / (float)ctx->n;

    if (ctx->have_prev) {
        float d = nn_ms - ctx->prev_nn;
        ctx->n_pairs++;
        ctx->mean_sq_diff += (d * d - ctx->mean_sq_diff) / (float)ctx->n_pairs;
        if (fabsf(d) > HRV_CFG_PNN_THRESHOLD_MS) {
            ctx->nn_thresh++;
        }
    }
    ctx->prev_nn = nn_ms;
    ctx->have_prev = true;
}

void hrv_td_break(hrv_td_ctx_t *ctx)
{
    ctx->have_prev = false;
}

hrv_td_result_t hrv_td_result(const hrv_td_ctx_t *ctx)
{
    hrv_td_result_t r;
    r.n = ctx->n;
    r.mean_nn = (ctx->n > 0) ? ctx->mean : NAN;
    if (ctx->n >= 2) {
        /* population variance -> sample variance (ddof=1) */
        float svar = ctx->var * (float)ctx->n / (float)(ctx->n - 1);
        r.sdnn = sqrtf(svar);
    } else {
        r.sdnn = NAN;
    }
    if (ctx->n_pairs > 0) {
        r.rmssd = sqrtf(ctx->mean_sq_diff);
        r.pnn = 100.0f * (float)ctx->nn_thresh / (float)(ctx->n_pairs + 1u);
    } else {
        r.rmssd = NAN;
        r.pnn = NAN;
    }
    return r;
}

/*
 * hrv_ringbuf.h — static float ring buffer (overwrite-oldest) used to
 * hold the (t, NN) analysis window for frequency-domain processing.
 * Capacity is fixed at compile time (HRV_CFG_WINDOW_MAX_IBI); storage
 * lives inside the struct, no allocation.
 */
#ifndef HRV_RINGBUF_H
#define HRV_RINGBUF_H

#include <stdint.h>

#include "hrv_config.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float buf[HRV_CFG_WINDOW_MAX_IBI];
    uint16_t head;  /* next write slot */
    uint16_t count; /* elements stored (<= capacity) */
} hrv_ringbuf_t;

void hrv_ringbuf_init(hrv_ringbuf_t *rb);

/* Append one value, overwriting the oldest when full. */
void hrv_ringbuf_push(hrv_ringbuf_t *rb, float v);

uint16_t hrv_ringbuf_count(const hrv_ringbuf_t *rb);

/* Value at logical index i (0 = oldest). No bounds check beyond count. */
float hrv_ringbuf_get(const hrv_ringbuf_t *rb, uint16_t i);

/* Copy contents oldest-first into out (size >= count). */
void hrv_ringbuf_linearize(const hrv_ringbuf_t *rb, float *out);

#ifdef __cplusplus
}
#endif

#endif /* HRV_RINGBUF_H */

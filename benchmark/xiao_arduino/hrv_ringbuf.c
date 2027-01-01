#include "hrv_ringbuf.h"

#include <string.h>

void hrv_ringbuf_init(hrv_ringbuf_t *rb)
{
    rb->head = 0;
    rb->count = 0;
}

void hrv_ringbuf_push(hrv_ringbuf_t *rb, float v)
{
    rb->buf[rb->head] = v;
    rb->head = (uint16_t)((rb->head + 1u) % HRV_CFG_WINDOW_MAX_IBI);
    if (rb->count < HRV_CFG_WINDOW_MAX_IBI) {
        rb->count++;
    }
}

uint16_t hrv_ringbuf_count(const hrv_ringbuf_t *rb)
{
    return rb->count;
}

float hrv_ringbuf_get(const hrv_ringbuf_t *rb, uint16_t i)
{
    uint16_t start =
        (uint16_t)((rb->head + HRV_CFG_WINDOW_MAX_IBI - rb->count) %
                   HRV_CFG_WINDOW_MAX_IBI);
    return rb->buf[(start + i) % HRV_CFG_WINDOW_MAX_IBI];
}

void hrv_ringbuf_linearize(const hrv_ringbuf_t *rb, float *out)
{
    uint16_t start =
        (uint16_t)((rb->head + HRV_CFG_WINDOW_MAX_IBI - rb->count) %
                   HRV_CFG_WINDOW_MAX_IBI);
    uint16_t first = (uint16_t)(HRV_CFG_WINDOW_MAX_IBI - start);
    if (first > rb->count) {
        first = rb->count;
    }
    memcpy(out, &rb->buf[start], (size_t)first * sizeof(float));
    if (first < rb->count) {
        memcpy(out + first, rb->buf,
               (size_t)(rb->count - first) * sizeof(float));
    }
}

/* Unit tests: static ring buffer. */
#include <stdio.h>

#include "hrv_ringbuf.h"

static int failures = 0;

static void expect(int cond, const char *msg)
{
    if (!cond) {
        printf("FAIL %s\n", msg);
        failures++;
    } else {
        printf("ok   %s\n", msg);
    }
}

int main(void)
{
    hrv_ringbuf_t rb;
    hrv_ringbuf_init(&rb);
    expect(hrv_ringbuf_count(&rb) == 0, "empty after init");

    /* partial fill */
    for (int i = 1; i <= 10; i++) {
        hrv_ringbuf_push(&rb, (float)i);
    }
    expect(hrv_ringbuf_count(&rb) == 10, "count after 10 pushes");
    expect(hrv_ringbuf_get(&rb, 0) == 1.0f, "oldest is 1");
    expect(hrv_ringbuf_get(&rb, 9) == 10.0f, "newest is 10");

    /* overflow: capacity HRV_CFG_WINDOW_MAX_IBI (default 512) */
    hrv_ringbuf_init(&rb);
    const int total = HRV_CFG_WINDOW_MAX_IBI + 88;
    for (int i = 1; i <= total; i++) {
        hrv_ringbuf_push(&rb, (float)i);
    }
    expect(hrv_ringbuf_count(&rb) == HRV_CFG_WINDOW_MAX_IBI,
           "count saturates at capacity");
    expect(hrv_ringbuf_get(&rb, 0) == (float)(total - HRV_CFG_WINDOW_MAX_IBI + 1),
           "oldest overwritten");
    expect(hrv_ringbuf_get(&rb, HRV_CFG_WINDOW_MAX_IBI - 1) == (float)total,
           "newest kept");

    static float out[HRV_CFG_WINDOW_MAX_IBI];
    hrv_ringbuf_linearize(&rb, out);
    int lin_ok = 1;
    for (int i = 0; i < HRV_CFG_WINDOW_MAX_IBI; i++) {
        if (out[i] != (float)(total - HRV_CFG_WINDOW_MAX_IBI + 1 + i)) {
            lin_ok = 0;
            break;
        }
    }
    expect(lin_ok, "linearize order");

    if (failures) {
        printf("%d FAILURES\n", failures);
        return 1;
    }
    printf("all ringbuf tests passed\n");
    return 0;
}

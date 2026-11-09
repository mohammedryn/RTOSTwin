#include "runtime.h"
#include <stddef.h>
bool rtostwin_health_delta(unsigned width, uint64_t before, uint64_t after,
                           uint64_t max_advance, uint32_t *out)
{
    uint64_t delta;
    if (out == NULL) return false;
    *out=0u;
    if (width == 32u) {
        if (before > UINT32_MAX || after > UINT32_MAX || max_advance > UINT32_MAX)
            return false;
        delta=(uint32_t)((uint32_t)after-(uint32_t)before);
    } else if (width == 64u) {
        delta=after-before;
    } else return false;
    if (delta > max_advance || delta > UINT32_MAX) return false;
    *out=(uint32_t)delta;
    return true;
}

bool rtostwin_health_interval(const rtostwin_health_counter_sample_t *a,
                              const rtostwin_health_counter_sample_t *b,
                              uint32_t skew, uint32_t *elapsed, uint32_t *idle)
{
    uint64_t ticks, product, bound;
    if (elapsed == NULL || idle == NULL) return false;
    *elapsed=*idle=0u;
    if (a == NULL || b == NULL || !a->clock_epoch || !a->clock_hz ||
        !a->counter_epoch || !a->counter_hz || !a->idle_id || !a->idle_generation ||
        a->timestamp==UINT64_MAX || b->timestamp==UINT64_MAX || b->timestamp<=a->timestamp ||
        a->clock_epoch!=b->clock_epoch || a->clock_hz!=b->clock_hz ||
        a->counter_epoch!=b->counter_epoch || a->counter_hz!=b->counter_hz ||
        a->width!=b->width || a->idle_id!=b->idle_id || a->idle_generation!=b->idle_generation)
        return false;
    ticks=b->timestamp-a->timestamp;
    if (ticks>UINT64_MAX/a->counter_hz) return false;
    product=ticks*a->counter_hz;
    bound=product/a->clock_hz + (product%a->clock_hz != 0u);
    if (bound>UINT64_MAX-skew) return false;
    bound+=skew;
    if (!rtostwin_health_delta(a->width,a->total,b->total,bound,elapsed) || !*elapsed ||
        !rtostwin_health_delta(a->width,a->idle,b->idle,bound,idle) || *idle>*elapsed) {
        *elapsed=*idle=0u; return false;
    }
    return true;
}

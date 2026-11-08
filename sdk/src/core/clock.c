#include "internal.h"
#include <rtostwin/clock.h>

static rtostwin_clock_info_t s_clock;
static rtostwin_clock_info_t s_history[2];
uint32_t rtostwin_clock_frequency(void) { return s_clock.frequency_hz; }
uint32_t rtostwin_clock_epoch(void) { return s_clock.epoch; }

void rtostwin_clock_context(uint32_t epoch, rtostwin_clock_info_t *out)
{
    uint32_t saved=rtostwin_port_lock();
    *out=s_history[epoch&1u];
    if(out->epoch!=epoch) {
        out->epoch=epoch; out->frequency_hz=0u; out->reason=0u;
    }
    rtostwin_port_unlock(saved);
}

void rtostwin_clock_reset(void)
{
    s_clock.frequency_hz = s_clock.epoch = s_clock.reason = 0u;
    s_history[0]=s_history[1]=s_clock;
}

rtostwin_status_t rtostwin_clock_discontinuity(uint32_t frequency_hz, uint32_t reason)
{
    uint32_t saved;
    if (frequency_hz == 0u) return RTOSTWIN_STATUS_INVALID;
    saved = rtostwin_port_lock();
    if (!rtostwin_core_initialized()) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    if (s_clock.epoch == UINT32_MAX) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_FULL;
    }
    s_clock.frequency_hz = frequency_hz;
    s_clock.reason = reason;
    s_clock.epoch++;
    s_history[s_clock.epoch&1u]=s_clock;
    rtostwin_stats_add(&rtostwin_stats.clock_discontinuities, 1u);
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}

rtostwin_status_t rtostwin_get_clock_info(rtostwin_clock_info_t *out)
{
    uint32_t saved;
    if (out == NULL) return RTOSTWIN_STATUS_INVALID;
    saved = rtostwin_port_lock();
    if (!rtostwin_core_initialized()) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    *out = s_clock;
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}

rtostwin_status_t rtostwin_clock32_reset(rtostwin_clock32_t *clock, uint64_t max_guard_gap)
{
    const rtostwin_clock32_t empty = {0u, 0u, 0u, 0u, false, true};
    if (clock == NULL || max_guard_gap == 0u) return RTOSTWIN_STATUS_INVALID;
    *clock = empty;
    clock->max_guard_gap = max_guard_gap;
    return RTOSTWIN_STATUS_OK;
}

rtostwin_status_t rtostwin_clock32_sample(rtostwin_clock32_t *clock, uint32_t raw,
                                       uint64_t guard, uint64_t *out)
{
    uint32_t elapsed;
    if (clock == NULL || out == NULL) return RTOSTWIN_STATUS_INVALID;
    *out = RTOSTWIN_TIME_UNKNOWN;
    if (!clock->valid) return RTOSTWIN_STATUS_NOT_READY;
    if (guard == RTOSTWIN_TIME_UNKNOWN) {
        clock->valid = false;
        return RTOSTWIN_STATUS_NOT_READY;
    }
    if (clock->initialized) {
        if (guard < clock->last_guard || guard - clock->last_guard > clock->max_guard_gap) {
            clock->valid = false;
            return RTOSTWIN_STATUS_NOT_READY;
        }
        elapsed = raw - clock->last_raw;
        if (UINT64_MAX - clock->value <= elapsed) {
            clock->valid = false;
            return RTOSTWIN_STATUS_NOT_READY;
        }
        clock->value += elapsed;
    } else {
        clock->value = raw;
        clock->initialized = true;
    }
    clock->last_raw = raw;
    clock->last_guard = guard;
    *out = clock->value;
    return RTOSTWIN_STATUS_OK;
}

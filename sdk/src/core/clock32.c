#include <rtostwin/clock.h>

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

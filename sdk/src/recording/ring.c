#include "ring.h"
#include <rtostwin/config.h>
#include <rtostwin/port.h>
#if RTOSTWIN_RETAIN_HISTORY
#include "panic/panic_history.h"
#endif
#if RTOSTWIN_PROFILE == RTOSTWIN_PROFILE_FLIGHT
#include "flight/flight.h"
#include "core/internal.h"
#endif

static rtostwin_event_t rtostwin_event_storage[RTOSTWIN_RECORD_CAPACITY];
static uint32_t rtostwin_epoch_storage[RTOSTWIN_RECORD_CAPACITY];
static uint16_t s_read, s_write, s_count;

void rtostwin_ring_reset(void)
{
    /* Called under the lifecycle lock. Old slots remain inaccessible; no large
     * array clear belongs in a masked region. Publication overwrites whole slots. */
    s_read = s_write = s_count = 0u;
#if RTOSTWIN_RETAIN_HISTORY
    rtostwin_history_bind();
#endif
}

uint16_t rtostwin_ring_count(void)
{
    uint32_t saved = rtostwin_port_lock();
    uint16_t count = s_count;
    rtostwin_port_unlock(saved);
    return count;
}

rtostwin_status_t rtostwin_ring_publish(const rtostwin_event_t *event)
{
    return rtostwin_ring_publish_epoch(event,0u);
}

rtostwin_status_t rtostwin_ring_publish_epoch(const rtostwin_event_t *event, uint32_t epoch)
{
    uint32_t saved;
    if (event == NULL) return RTOSTWIN_STATUS_INVALID;
    saved = rtostwin_port_lock();
    if (s_count == RTOSTWIN_RECORD_CAPACITY) {
#if RTOSTWIN_PROFILE == RTOSTWIN_PROFILE_FLIGHT
        if (rtostwin_flight_armed()) {
            if (++s_read == RTOSTWIN_RECORD_CAPACITY) s_read = 0u;
            --s_count;
            rtostwin_stats_add(&rtostwin_stats.history_overwritten, 1u);
        } else
#endif
        {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_FULL;
        }
    }
    rtostwin_event_storage[s_write] = *event;
    rtostwin_epoch_storage[s_write] = epoch;
    if (++s_write == RTOSTWIN_RECORD_CAPACITY) s_write = 0u;
    s_count++; /* Publish only after the entire fixed-size slot is copied. */
#if RTOSTWIN_RETAIN_HISTORY
    /* A separate transaction; failure leaves history unavailable, never a torn ring copy. */
    (void)rtostwin_history_publish(event,epoch);
#endif
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}

rtostwin_status_t rtostwin_ring_peek_at(uint16_t offset, rtostwin_event_t *out)
{
    uint32_t epoch;
    return rtostwin_ring_peek_epoch(offset,out,&epoch);
}

rtostwin_status_t rtostwin_ring_peek_epoch(uint16_t offset, rtostwin_event_t *out, uint32_t *epoch)
{
    uint32_t saved, index;
    if (out == NULL || epoch == NULL) return RTOSTWIN_STATUS_INVALID;
    saved = rtostwin_port_lock();
    if (offset >= s_count) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    index = (uint32_t)s_read + offset;
    if (index >= RTOSTWIN_RECORD_CAPACITY) index -= RTOSTWIN_RECORD_CAPACITY;
    *out = rtostwin_event_storage[index];
    *epoch = rtostwin_epoch_storage[index];
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}

rtostwin_status_t rtostwin_ring_peek(rtostwin_event_t *out)
{
    return rtostwin_ring_peek_at(0u, out);
}

rtostwin_status_t rtostwin_ring_consume(uint16_t count)
{
    uint32_t saved = rtostwin_port_lock();
    uint32_t index;
    if (count > s_count) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_INVALID;
    }
    index = (uint32_t)s_read + count;
    if (index >= RTOSTWIN_RECORD_CAPACITY) index -= RTOSTWIN_RECORD_CAPACITY;
    s_read = (uint16_t)index;
    s_count -= count;
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}

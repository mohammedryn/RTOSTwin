#include "ring.h"
#include "event_ids.h"
#include "core/internal.h"

static uint32_t s_sequence;
void rtostwin_recorder_reset(void) { s_sequence = 0u; rtostwin_ring_reset(); }

static rtostwin_status_t record(uint16_t id, uint32_t arg0, uint32_t arg1, uint16_t flags)
{
    uint32_t saved;
    rtostwin_event_t event;
    rtostwin_status_t result;
    saved = rtostwin_port_lock();
    if (!rtostwin_core_running()) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    if (id < RTOSTWIN_APPLICATION_EVENT_MIN) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_INVALID;
    }
    if ((rtostwin_core_categories() & RTOSTWIN_CATEGORY_APPLICATION) == 0u) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_OK; /* Intentional filtering is not recorder loss. */
    }
    if (rtostwin_clock_frequency() == 0u) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    event.sequence = s_sequence++;
    event.timestamp = rtostwin_port_time_now();
    event.id = id; event.flags = flags; event.arg0 = arg0; event.arg1 = arg1;
    result = event.timestamp == RTOSTWIN_TIME_UNKNOWN ? RTOSTWIN_STATUS_NOT_READY :
             rtostwin_ring_publish(&event);
    if (result == RTOSTWIN_STATUS_OK) rtostwin_stats_add(&rtostwin_stats.records_written, 1u);
    else rtostwin_stats_add(&rtostwin_stats.recorder_dropped, 1u);
    rtostwin_port_unlock(saved);
    return result;
}

rtostwin_status_t rtostwin_record(uint16_t id, uint32_t arg0, uint32_t arg1)
{
    return record(id, arg0, arg1, 0u);
}
rtostwin_status_t rtostwin_record_isr(uint16_t id, uint32_t arg0, uint32_t arg1)
{
    return record(id, arg0, arg1, RTOSTWIN_EVENT_FLAG_ISR);
}

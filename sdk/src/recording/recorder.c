#include "ring.h"
#include "event_ids.h"
#include "core/internal.h"
#include <rtostwin/events.h>
#if RTOSTWIN_PROFILE == RTOSTWIN_PROFILE_FLIGHT
#include "flight/flight.h"
#endif

static uint32_t s_sequence;
static bool s_attempted;
#if (RTOSTWIN_COMPILED_CATEGORIES & 4u) != 0u
#define RTOSTWIN_ISR_DEPTH_LIMIT 32u
static uint16_t s_isr_stack[RTOSTWIN_ISR_DEPTH_LIMIT];
static uint16_t s_isr_depth;
static uint32_t s_isr_overflow;
static bool s_isr_overflow_saturated;
#endif
void rtostwin_recorder_pause(void)
{
#if (RTOSTWIN_COMPILED_CATEGORIES & 4u) != 0u
    s_isr_depth=0u; s_isr_overflow=0u; s_isr_overflow_saturated=false;
#endif
}
void rtostwin_recorder_reset(void)
{
    s_sequence=0u; s_attempted=false;
#if (RTOSTWIN_COMPILED_CATEGORIES & 4u) != 0u
    rtostwin_recorder_pause();
#endif
    rtostwin_ring_reset();
#if RTOSTWIN_PROFILE == RTOSTWIN_PROFILE_FLIGHT
    rtostwin_flight_reset();
#endif
}
bool rtostwin_recorder_last_sequence(uint32_t *out)
{
    *out=s_sequence-1u;
    return s_attempted;
}

static rtostwin_status_t record(uint16_t id, uint32_t arg0, uint32_t arg1, uint16_t flags, uint32_t category)
{
    uint32_t saved;
    rtostwin_event_t event;
    rtostwin_status_t result;
    saved = rtostwin_port_lock();
    if (!rtostwin_core_running()) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
#if RTOSTWIN_PROFILE == RTOSTWIN_PROFILE_FLIGHT
    if (!rtostwin_flight_recording()) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
#endif
    if (category == RTOSTWIN_CATEGORY_APPLICATION && id < RTOSTWIN_APPLICATION_EVENT_MIN) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_INVALID;
    }
    if ((rtostwin_core_categories() & category) == 0u) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_OK; /* Intentional filtering is not recorder loss. */
    }
    if (rtostwin_clock_frequency() == 0u) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    event.sequence = s_sequence++;
    s_attempted=true;
    event.timestamp = rtostwin_port_time_now();
    event.id = id; event.flags = flags; event.arg0 = arg0; event.arg1 = arg1;
    result = event.timestamp == RTOSTWIN_TIME_UNKNOWN ? RTOSTWIN_STATUS_NOT_READY :
             rtostwin_ring_publish_epoch(&event,rtostwin_clock_epoch());
    if (result == RTOSTWIN_STATUS_OK) {
        rtostwin_stats_add(&rtostwin_stats.records_written, 1u);
#if RTOSTWIN_PROFILE == RTOSTWIN_PROFILE_FLIGHT
        rtostwin_flight_recorded();
#endif
    }
    else rtostwin_stats_add(&rtostwin_stats.recorder_dropped, 1u);
    rtostwin_port_unlock(saved);
    return result;
}

#if RTOSTWIN_PROFILE == RTOSTWIN_PROFILE_FLIGHT
rtostwin_status_t rtostwin_recorder_trigger(uint32_t reason, uint16_t post)
{
    uint32_t saved;
    uint16_t count, pre, remove;
    rtostwin_event_t event;
    rtostwin_status_t result;
    if (post >= RTOSTWIN_RECORD_CAPACITY) return RTOSTWIN_STATUS_INVALID;
    saved = rtostwin_port_lock();
    if (!rtostwin_core_running() || rtostwin_clock_frequency() == 0u) result = RTOSTWIN_STATUS_NOT_READY;
    else if (!rtostwin_flight_armed()) result = RTOSTWIN_STATUS_BUSY;
    else {
        event.timestamp = rtostwin_port_time_now();
        if (event.timestamp == RTOSTWIN_TIME_UNKNOWN) result = RTOSTWIN_STATUS_NOT_READY;
        else {
            count = rtostwin_ring_count();
            pre = (uint16_t)(RTOSTWIN_RECORD_CAPACITY - post - 1u);
            if (pre > count) pre = count;
            remove = (uint16_t)(count - pre);
            (void)rtostwin_ring_consume(remove);
            rtostwin_stats_add(&rtostwin_stats.history_overwritten, remove);
            event.sequence = s_sequence++;
            s_attempted = true;
            event.id = 0x4001u; event.flags = 0u; event.arg0 = reason; event.arg1 = event.sequence;
            result = rtostwin_ring_publish_epoch(&event, rtostwin_clock_epoch());
            if (result == RTOSTWIN_STATUS_OK) {
                rtostwin_stats_add(&rtostwin_stats.records_written, 1u);
                rtostwin_flight_triggered(reason, post, event.sequence, pre);
            }
        }
    }
    rtostwin_port_unlock(saved);
    return result;
}
#endif

rtostwin_status_t rtostwin_record(uint16_t id, uint32_t arg0, uint32_t arg1)
{
    return record(id, arg0, arg1, 0u, RTOSTWIN_CATEGORY_APPLICATION);
}
rtostwin_status_t rtostwin_record_isr(uint16_t id, uint32_t arg0, uint32_t arg1)
{
    return record(id, arg0, arg1, RTOSTWIN_EVENT_FLAG_ISR, RTOSTWIN_CATEGORY_APPLICATION);
}

#if (RTOSTWIN_COMPILED_CATEGORIES & 4u) != 0u
static void isr_overflow_loss(void)
{
    if ((rtostwin_core_categories() & RTOSTWIN_CATEGORY_ISR) != 0u) {
        ++s_sequence;
        s_attempted = true;
        rtostwin_stats_add(&rtostwin_stats.recorder_dropped, 1u);
    }
}

rtostwin_status_t rtostwin_isr_enter(uint16_t irq)
{
    uint32_t saved = rtostwin_port_lock();
    rtostwin_status_t result;
    if (!rtostwin_core_running()
#if RTOSTWIN_PROFILE == RTOSTWIN_PROFILE_FLIGHT
        || !rtostwin_flight_recording()
#endif
    ) result = RTOSTWIN_STATUS_NOT_READY;
    else if (s_isr_depth == RTOSTWIN_ISR_DEPTH_LIMIT || s_isr_overflow != 0u || s_isr_overflow_saturated) {
        if (s_isr_overflow == UINT32_MAX) s_isr_overflow_saturated = true;
        else ++s_isr_overflow;
        isr_overflow_loss();
        result = RTOSTWIN_STATUS_FULL;
    }
    else {
        s_isr_stack[s_isr_depth++] = irq;
        result = record(0x2000u, irq, s_isr_depth, RTOSTWIN_EVENT_FLAG_ISR, RTOSTWIN_CATEGORY_ISR);
    }
    rtostwin_port_unlock(saved);
    return result;
}

rtostwin_status_t rtostwin_isr_exit(uint16_t irq)
{
    uint32_t saved = rtostwin_port_lock();
    rtostwin_status_t result;
    if (!rtostwin_core_running()
#if RTOSTWIN_PROFILE == RTOSTWIN_PROFILE_FLIGHT
        || !rtostwin_flight_recording()
#endif
    ) result = RTOSTWIN_STATUS_NOT_READY;
    else if (s_isr_overflow != 0u || s_isr_overflow_saturated) {
        if (!s_isr_overflow_saturated) --s_isr_overflow;
        isr_overflow_loss();
        result = RTOSTWIN_STATUS_FULL;
    }
    else if (s_isr_depth == 0u || s_isr_stack[s_isr_depth - 1u] != irq) result = RTOSTWIN_STATUS_INVALID;
    else {
        result = record(0x2001u, irq, s_isr_depth, RTOSTWIN_EVENT_FLAG_ISR, RTOSTWIN_CATEGORY_ISR);
        --s_isr_depth;
    }
    rtostwin_port_unlock(saved);
    return result;
}

#else
rtostwin_status_t rtostwin_isr_enter(uint16_t irq) { (void)irq; return RTOSTWIN_STATUS_UNSUPPORTED; }
rtostwin_status_t rtostwin_isr_exit(uint16_t irq) { (void)irq; return RTOSTWIN_STATUS_UNSUPPORTED; }
#endif

rtostwin_status_t rtostwin_record_builtin(uint16_t id, uint32_t arg0, uint32_t arg1, uint16_t flags, uint32_t category)
{
    bool valid=(category==RTOSTWIN_CATEGORY_SCHEDULER && id>=0x1000u && id<=0x1004u) ||
        (category==RTOSTWIN_CATEGORY_SYNCHRONIZATION && ((id>=0x3000u && id<=0x3002u) || id==0x3010u || id==0x3011u)) ||
        ((category==RTOSTWIN_CATEGORY_SCHEDULER || category==RTOSTWIN_CATEGORY_SYNCHRONIZATION) && id==0x4002u);
    if(!valid || (flags & ~1u)!=0u) return RTOSTWIN_STATUS_INVALID;
    return record(id,arg0,arg1,flags,category);
}
void rtostwin_record_unavailable(uint32_t category)
{
    uint32_t saved=rtostwin_port_lock();
    if(rtostwin_core_running() && (rtostwin_core_categories() & category)!=0u
#if RTOSTWIN_PROFILE == RTOSTWIN_PROFILE_FLIGHT
       && rtostwin_flight_recording()
#endif
    ) {
        ++s_sequence; s_attempted=true; rtostwin_stats_add(&rtostwin_stats.recorder_dropped,1u);
    }
    rtostwin_port_unlock(saved);
}

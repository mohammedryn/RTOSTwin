#include "flight.h"
#include "core/internal.h"
#include "core/transfer.h"
#include "recording/ring.h"
#include "protocol/v2.h"
#include "protocol/metadata.h"

static rtostwin_flight_info_t s_flight;
static bool s_summary, s_terminal;
void rtostwin_flight_reset(void)
{
    const rtostwin_flight_info_t empty = {RTOSTWIN_FLIGHT_ARMED,0u,0u,0u,0u,0u,0u,0u};
    s_flight = empty;
    s_summary = false;
    s_terminal = false;
}
bool rtostwin_flight_armed(void) { return s_flight.state == RTOSTWIN_FLIGHT_ARMED; }
bool rtostwin_flight_recording(void)
{ return s_flight.state == RTOSTWIN_FLIGHT_ARMED || s_flight.state == RTOSTWIN_FLIGHT_POST_TRIGGER; }
void rtostwin_flight_recorded(void)
{
    if (s_flight.state == RTOSTWIN_FLIGHT_POST_TRIGGER && ++s_flight.post_captured == s_flight.post_target)
        s_flight.state = RTOSTWIN_FLIGHT_FROZEN;
}
void rtostwin_flight_triggered(uint32_t reason, uint16_t post, uint32_t sequence, uint16_t pre)
{
    s_flight.reason = reason;
    s_flight.trigger_sequence = sequence;
    s_flight.pre_records = pre;
    s_flight.post_target = post;
    s_flight.post_captured = s_flight.exported_records = 0u;
    s_flight.state = post ? RTOSTWIN_FLIGHT_POST_TRIGGER : RTOSTWIN_FLIGHT_FROZEN;
    s_summary = true;
}
bool rtostwin_flight_exportable(void)
{ return s_flight.state == RTOSTWIN_FLIGHT_FROZEN || s_flight.state == RTOSTWIN_FLIGHT_EXPORTING; }
void rtostwin_flight_failed(void)
{
    uint32_t saved = rtostwin_port_lock();
    s_terminal = false; /* A fresh terminal follows the failure LOSS. */
    rtostwin_port_unlock(saved);
}
uint16_t rtostwin_flight_cursor(void)
{
    uint32_t saved = rtostwin_port_lock();
    uint16_t cursor = s_flight.exported_records;
    rtostwin_port_unlock(saved); return cursor;
}
void rtostwin_flight_advance(uint16_t count)
{
    uint32_t saved = rtostwin_port_lock();
    s_flight.exported_records = (uint16_t)(s_flight.exported_records + count);
    rtostwin_port_unlock(saved);
}
bool rtostwin_flight_summary_pending(void)
{
    uint32_t saved = rtostwin_port_lock();
    bool pending;
    if (!s_summary && !s_terminal && s_flight.exported_records == rtostwin_ring_count() &&
        rtostwin_transfer_quiescent()) {
        s_summary = true;
        s_terminal = true;
    }
    pending = s_summary;
    rtostwin_port_unlock(saved); return pending;
}
void rtostwin_flight_summary(uint8_t out[20])
{
    rtostwin_v2_put16(out, 1u);
    rtostwin_v2_put16(out + 2u, s_terminal ? 4u : 3u); /* Local export, not host delivery. */
    rtostwin_v2_put32(out + 4u, s_flight.reason);
    rtostwin_v2_put32(out + 8u, s_flight.trigger_sequence);
    rtostwin_v2_put16(out + 12u, s_flight.pre_records);
    rtostwin_v2_put16(out + 14u, s_flight.post_target);
    rtostwin_v2_put16(out + 16u, s_flight.post_captured);
    rtostwin_v2_put16(out + 18u, 0u);
}
void rtostwin_flight_summary_committed(void)
{
    uint32_t saved = rtostwin_port_lock();
    s_summary = false; s_flight.state = RTOSTWIN_FLIGHT_EXPORTING;
    rtostwin_port_unlock(saved);
}

rtostwin_status_t rtostwin_get_flight_info(rtostwin_flight_info_t *out)
{
    uint32_t saved;
    if (out == NULL) return RTOSTWIN_STATUS_INVALID;
    saved = rtostwin_port_lock();
    if (!rtostwin_core_initialized()) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_NOT_READY; }
    *out = s_flight;
    out->retained_records = rtostwin_ring_count();
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}
rtostwin_status_t rtostwin_rearm(void)
{
    uint32_t saved;
    rtostwin_status_t result = rtostwin_core_service_enter();
    if (result != RTOSTWIN_STATUS_OK) return result;
    saved = rtostwin_port_lock();
    if (!rtostwin_flight_exportable() || s_summary || !s_terminal ||
        s_flight.exported_records != rtostwin_ring_count() || !rtostwin_transfer_quiescent())
        result = RTOSTWIN_STATUS_BUSY;
    else {
        rtostwin_ring_reset(); rtostwin_recorder_pause(); rtostwin_flight_reset();
        rtostwin_protocol_replay(); /* Each capture has a complete context prelude. */
    }
    rtostwin_port_unlock(saved);
    rtostwin_core_service_leave();
    return result;
}

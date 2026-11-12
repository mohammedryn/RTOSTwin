#include "internal.h"
#include "transfer.h"
#include "protocol/metadata.h"
#if RTOSTWIN_PROFILE == RTOSTWIN_PROFILE_FLIGHT
#include "flight/flight.h"
#if (RTOSTWIN_COMPILED_CATEGORIES & 16u) != 0u
#include "health/health.h"
#endif
#endif

rtostwin_poll_result_t rtostwin_poll(uint16_t max_records)
{
    rtostwin_poll_result_t result={0u,0u,RTOSTWIN_STATUS_OK};
    rtostwin_status_t prepared, sent;
    uint16_t queued_bytes;
    bool attempted;
    result.status=rtostwin_core_service_enter();
    if(result.status!=RTOSTWIN_STATUS_OK) return result;
#if RTOSTWIN_PROFILE == RTOSTWIN_PROFILE_FLIGHT
    {
        uint32_t saved = rtostwin_port_lock();
        bool exportable = rtostwin_flight_exportable();
        bool running = rtostwin_core_running();
        rtostwin_port_unlock(saved);
        if (!exportable) {
            if (max_records != 0u && !running) result.status = RTOSTWIN_STATUS_NOT_READY;
#if (RTOSTWIN_COMPILED_CATEGORIES & 16u) != 0u
            if (max_records != 0u && running && (rtostwin_core_categories() & RTOSTWIN_CATEGORY_HEALTH)) {
                rtostwin_clock_info_t clock;
                uint64_t now;
                saved = rtostwin_port_lock();
                (void)rtostwin_get_clock_info(&clock);
                now = rtostwin_port_time_now();
                rtostwin_port_unlock(saved);
                rtostwin_health_service(&clock, now);
            }
#endif
            rtostwin_core_service_leave(); return result;
        }
    }
#endif
    if(max_records!=0u) {
        prepared=rtostwin_protocol_prepare(max_records,&result.records_processed,&queued_bytes);
        sent=rtostwin_transfer_send_bytes(&result.bytes_submitted,&attempted);
        result.status=!attempted && sent==RTOSTWIN_STATUS_NOT_READY ? prepared : sent;
        if(!attempted && result.status==RTOSTWIN_STATUS_NOT_READY && rtostwin_core_running())
            result.status=RTOSTWIN_STATUS_OK; /* An initialized idle stream. */
    }
    rtostwin_core_service_leave();
    return result;
}

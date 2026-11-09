#ifndef RTOSTWIN_PORTABLE_H
#define RTOSTWIN_PORTABLE_H
#include <rtostwin/config.h>
#include <rtostwin/clock.h>
#ifdef __cplusplus
extern "C" {
#endif

rtostwin_status_t rtostwin_init(const rtostwin_config_t *config);
/* Optional application identities: task-only, after init and before start/first
 * frame. NULL marks the corresponding build identity unknown. Init opens a new
 * local session; the application may supply its own boot/session identifier. */
rtostwin_status_t rtostwin_set_session_id(uint32_t session_id);
rtostwin_status_t rtostwin_set_build_identity(const uint8_t firmware_id[20], const uint8_t sdk_id[32]);
rtostwin_status_t rtostwin_start(void);
/* Stops new recording immediately; BUSY means accepted bytes are still owned. */
rtostwin_status_t rtostwin_stop(void);
/* Application IDs 0x8000..0xffff; task/ordinary IRQ contexts respectively. */
rtostwin_status_t rtostwin_record(uint16_t id, uint32_t arg0, uint32_t arg1);
rtostwin_status_t rtostwin_record_isr(uint16_t id, uint32_t arg0, uint32_t arg1);
/* Task/main-loop only. Queue at most max_records and submit at most one frame;
 * never wait for completion. Zero budget performs no clock/transport work.
 * Processed records may remain READY when bytes_submitted is zero/BUSY. */
rtostwin_poll_result_t rtostwin_poll(uint16_t max_records);
void rtostwin_tx_complete(bool success);
void rtostwin_get_stats(rtostwin_stats_t *out);

#ifdef __cplusplus
}
#endif

/* Per-translation-unit instrumentation switch; direct API arguments retain
 * ordinary C/C++ evaluation. Full resource-profile selection is separate. */
#ifndef RTOSTWIN_DISABLE_INSTRUMENTATION
#define RTOSTWIN_DISABLE_INSTRUMENTATION 0
#endif
#if RTOSTWIN_DISABLE_INSTRUMENTATION || RTOSTWIN_PROFILE == RTOSTWIN_PROFILE_DISABLED
#define RTOSTWIN_EVENT(id,arg0,arg1) ((void)0)
#else
#define RTOSTWIN_EVENT(id,arg0,arg1) ((void)rtostwin_record((id),(arg0),(arg1)))
#endif
#endif

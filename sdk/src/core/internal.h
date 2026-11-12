#ifndef RTOSTWIN_INTERNAL_H
#define RTOSTWIN_INTERNAL_H
#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>

extern rtostwin_stats_t rtostwin_stats;
void rtostwin_stats_add(uint32_t *counter, uint32_t amount);
bool rtostwin_core_running(void);
bool rtostwin_core_initialized(void);
rtostwin_status_t rtostwin_core_service_enter(void);
void rtostwin_core_service_leave(void);
uint32_t rtostwin_core_categories(void);
rtostwin_status_t rtostwin_config_validate(const rtostwin_config_t *config);
void rtostwin_clock_reset(void);
uint32_t rtostwin_clock_frequency(void); /* Caller holds the port lock. */
uint32_t rtostwin_clock_epoch(void); /* Caller holds the port lock. */
void rtostwin_clock_context(uint32_t epoch, rtostwin_clock_info_t *out);
rtostwin_status_t rtostwin_record_builtin(uint16_t id, uint32_t arg0, uint32_t arg1, uint16_t flags, uint32_t category);
void rtostwin_record_unavailable(uint32_t category);
void rtostwin_recorder_pause(void); /* Caller holds the port lock. */
void rtostwin_recorder_reset(void); /* Caller holds the port lock. */
bool rtostwin_recorder_last_sequence(uint32_t *out); /* Caller holds the port lock. */
#endif

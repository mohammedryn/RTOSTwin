#include <rtostwin/rtostwin.h>
#include <rtostwin/events.h>
#include "internal.h"
rtostwin_status_t rtostwin_init(const rtostwin_config_t *config) { return rtostwin_config_validate(config); }
rtostwin_status_t rtostwin_set_session_id(uint32_t id) { (void)id; return RTOSTWIN_STATUS_UNSUPPORTED; }
rtostwin_status_t rtostwin_set_build_identity(const uint8_t a[20], const uint8_t b[32]) { (void)a; (void)b; return RTOSTWIN_STATUS_UNSUPPORTED; }
rtostwin_status_t rtostwin_start(void) { return RTOSTWIN_STATUS_OK; }
rtostwin_status_t rtostwin_stop(void) { return RTOSTWIN_STATUS_OK; }
rtostwin_status_t rtostwin_record(uint16_t id,uint32_t a,uint32_t b) { (void)id; (void)a; (void)b; return RTOSTWIN_STATUS_UNSUPPORTED; }
rtostwin_status_t rtostwin_record_isr(uint16_t id,uint32_t a,uint32_t b) { (void)id; (void)a; (void)b; return RTOSTWIN_STATUS_UNSUPPORTED; }
rtostwin_poll_result_t rtostwin_poll(uint16_t n) { rtostwin_poll_result_t r={0,0,RTOSTWIN_STATUS_UNSUPPORTED}; (void)n; return r; }
void rtostwin_tx_complete(bool success) { (void)success; }
void rtostwin_get_stats(rtostwin_stats_t *out) { if(out) { const rtostwin_stats_t zero={0}; *out=zero; } }
rtostwin_status_t rtostwin_clock_discontinuity(uint32_t frequency,uint32_t reason) { (void)frequency; (void)reason; return RTOSTWIN_STATUS_UNSUPPORTED; }
rtostwin_status_t rtostwin_get_clock_info(rtostwin_clock_info_t *out) { return out ? RTOSTWIN_STATUS_UNSUPPORTED : RTOSTWIN_STATUS_INVALID; }
rtostwin_status_t rtostwin_set_object_map_provider(rtostwin_object_map_provider_t p,void *c) { (void)p; (void)c; return RTOSTWIN_STATUS_UNSUPPORTED; }
rtostwin_status_t rtostwin_isr_enter(uint16_t irq) { (void)irq; return RTOSTWIN_STATUS_UNSUPPORTED; }
rtostwin_status_t rtostwin_isr_exit(uint16_t irq) { (void)irq; return RTOSTWIN_STATUS_UNSUPPORTED; }

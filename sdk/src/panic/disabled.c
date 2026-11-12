#include <rtostwin/panic.h>
rtostwin_status_t rtostwin_panic_configure(const rtostwin_panic_config_t *p) { (void)p; return RTOSTWIN_STATUS_UNSUPPORTED; }
rtostwin_status_t rtostwin_panic_capture(const rtostwin_fault_input_t *p) { (void)p; return RTOSTWIN_STATUS_UNSUPPORTED; }
rtostwin_status_t rtostwin_panic_read(rtostwin_panic_t *p) { (void)p; return RTOSTWIN_STATUS_UNSUPPORTED; }
void rtostwin_panic_clear(void) { }
rtostwin_status_t rtostwin_panic_history_rearm(void) { return RTOSTWIN_STATUS_UNSUPPORTED; }
rtostwin_status_t rtostwin_panic_history_read(rtostwin_panic_history_record_t *p, uint32_t n, uint32_t *count) {
 (void)p; (void)n; (void)count; return RTOSTWIN_STATUS_UNSUPPORTED;
}

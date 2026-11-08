#include <rtostwin/port.h>

#ifndef RTOSTWIN_APPLICATION_HEADER
#error "Define RTOSTWIN_APPLICATION_HEADER with explicit application bindings"
#else
#include RTOSTWIN_APPLICATION_HEADER
#endif

uint64_t rtostwin_port_time_now(void) { return rtostwin_app_time_now(); }
uint32_t rtostwin_port_lock(void) { return rtostwin_app_lock(); }
void rtostwin_port_unlock(uint32_t saved_state) { rtostwin_app_unlock(saved_state); }
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data, size_t length)
{
    return rtostwin_app_tx_start(data, length);
}

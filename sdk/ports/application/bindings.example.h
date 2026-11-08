#ifndef RTOSTWIN_APPLICATION_BINDINGS_H
#define RTOSTWIN_APPLICATION_BINDINGS_H
#include <rtostwin/port.h>

/* Copy declarations into an application-owned header and provide definitions.
 * No peripheral, scheduler, clock, vector or callback is initialized here. */
uint64_t rtostwin_app_time_now(void);
uint32_t rtostwin_app_lock(void);
void rtostwin_app_unlock(uint32_t saved_state);
rtostwin_status_t rtostwin_app_tx_start(const uint8_t *data, size_t length);
#endif

#ifndef RTOSTWIN_UPLINK_BINDINGS_EXAMPLE_H
#define RTOSTWIN_UPLINK_BINDINGS_EXAMPLE_H
#include <rtostwin/uplink.h>

/* Supply these application-owned clock/interrupt-state bindings. Compile port.c
 * with RTOSTWIN_APPLICATION_HEADER="uplink_bindings.example.h" and uplink.c.
 * A real project should copy this header and select its own include path. */
uint64_t rtostwin_app_time_now(void);
uint32_t rtostwin_app_lock(void);
void rtostwin_app_unlock(uint32_t saved_state);
#define rtostwin_app_tx_start rtostwin_uplink_tx_start
#endif

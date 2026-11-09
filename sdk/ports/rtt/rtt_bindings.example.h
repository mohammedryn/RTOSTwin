#ifndef RTOSTWIN_RTT_BINDINGS_EXAMPLE_H
#define RTOSTWIN_RTT_BINDINGS_EXAMPLE_H
#include <rtostwin/rtt.h>
uint64_t rtostwin_app_time_now(void);
uint32_t rtostwin_app_lock(void);
void rtostwin_app_unlock(uint32_t saved_state);
#define rtostwin_app_tx_start rtostwin_rtt_tx_start
#endif

#ifndef RTOSTWIN_PORTABLE_H
#define RTOSTWIN_PORTABLE_H
#include <rtostwin/config.h>
#include <rtostwin/clock.h>
#ifdef __cplusplus
extern "C" {
#endif

rtostwin_status_t rtostwin_init(const rtostwin_config_t *config);
rtostwin_status_t rtostwin_start(void);
/* Stops new recording immediately; BUSY means accepted bytes are still owned. */
rtostwin_status_t rtostwin_stop(void);
void rtostwin_tx_complete(bool success);
void rtostwin_get_stats(rtostwin_stats_t *out);

#ifdef __cplusplus
}
#endif
#endif

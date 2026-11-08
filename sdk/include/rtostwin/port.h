#ifndef RTOSTWIN_PORT_H
#define RTOSTWIN_PORT_H
#include <rtostwin/types.h>
#ifdef __cplusplus
extern "C" {
#endif

/* Single-core task/ordinary-IRQ contexts only; no NMI/fault recording.
 * Lock/unlock restore the caller's interrupt state, including nested callers. */
uint64_t rtostwin_port_time_now(void);
uint32_t rtostwin_port_lock(void);
void rtostwin_port_unlock(uint32_t saved_state);
/* OK owns this immutable span until exactly one tx_complete notification.
 * Any other result owns nothing and must not notify. Inline completion is legal. */
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data, size_t length);

#ifdef __cplusplus
}
#endif
#endif

#ifndef RTOSTWIN_TRANSFER_H
#define RTOSTWIN_TRANSFER_H
#include <rtostwin/types.h>

/* Internal single-consumer interface. Lifecycle/queue/send are task-only;
 * completion may run in an ordinary IRQ. Call reset/owned under port lock. */
void rtostwin_transfer_reset(void);
bool rtostwin_transfer_owned(void);
rtostwin_status_t rtostwin_transfer_queue(const uint8_t *data, size_t length, uint16_t records);
rtostwin_status_t rtostwin_transfer_send(void);
#endif

#ifndef RTOSTWIN_EVENTS_H
#define RTOSTWIN_EVENTS_H
#include <rtostwin/types.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Ordinary maskable ISR contexts only. Pair calls in LIFO order. */
rtostwin_status_t rtostwin_isr_enter(uint16_t irq);
rtostwin_status_t rtostwin_isr_exit(uint16_t irq);
#ifdef __cplusplus
}
#endif
#endif

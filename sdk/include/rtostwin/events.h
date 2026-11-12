#ifndef RTOSTWIN_EVENTS_H
#define RTOSTWIN_EVENTS_H
#include <rtostwin/config.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Called in task service context; return one coherent complete object-map body.
 * The bounded provider supports up to 32 unnamed entries (names must be empty).
 * Transactions are nonzero and strictly increase when content changes. */
#define RTOSTWIN_OBJECT_MAP_MAX_BYTES (2u + 12u * RTOSTWIN_OBJECT_CAPACITY)
typedef rtostwin_status_t (*rtostwin_object_map_provider_t)(void *context, uint8_t *out,
    uint16_t capacity, uint16_t *length, uint32_t *transaction);
rtostwin_status_t rtostwin_set_object_map_provider(rtostwin_object_map_provider_t provider, void *context);

/* Ordinary maskable ISR contexts only. Pair calls in LIFO order. */
rtostwin_status_t rtostwin_isr_enter(uint16_t irq);
rtostwin_status_t rtostwin_isr_exit(uint16_t irq);
#ifdef __cplusplus
}
#endif
#endif

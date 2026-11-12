#ifndef RTOSTWIN_PANIC_HISTORY_H
#define RTOSTWIN_PANIC_HISTORY_H
#include "recording/ring.h"
#include "panic_slot.h"
#include <rtostwin/panic.h>
#include <rtostwin/config.h>
#ifndef RTOSTWIN_RETAIN_HISTORY_CAPACITY
#define RTOSTWIN_RETAIN_HISTORY_CAPACITY RTOSTWIN_RECORD_CAPACITY
#endif
#if RTOSTWIN_RETAIN_HISTORY_CAPACITY < 1 || RTOSTWIN_RETAIN_HISTORY_CAPACITY > 65535
#error "retained history capacity must be 1..65535"
#endif
/* Normal-context serialized publication/rearm; fault recovery must run with
 * normal writer suspended. Independently retained; never reads the live ring. */
void rtostwin_history_bind(void);
rtostwin_status_t rtostwin_history_rearm(const uint8_t id[20], uint32_t fingerprint);
rtostwin_status_t rtostwin_history_publish(const rtostwin_event_t *event, uint32_t epoch);
unsigned rtostwin_history_inline(const uint8_t id[20], uint32_t fingerprint, uint32_t epoch, volatile rtostwin_panic_slot_t *slot);
rtostwin_status_t rtostwin_history_read(const uint8_t id[20], uint32_t fingerprint, rtostwin_panic_history_record_t *out, uint32_t capacity, uint32_t *count);
#endif

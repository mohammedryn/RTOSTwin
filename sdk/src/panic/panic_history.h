#ifndef RTOSTWIN_PANIC_HISTORY_H
#define RTOSTWIN_PANIC_HISTORY_H
#include "recording/ring.h"
typedef struct { uint32_t count; rtostwin_event_t events[4]; uint32_t epochs[4]; } rtostwin_history_snapshot_t;
/* Normal-context serialized publication/rearm; fault recovery must run with
 * normal writer suspended. Independently retained; never reads the live ring. */
rtostwin_status_t rtostwin_history_rearm(const uint8_t id[20], uint32_t fingerprint);
rtostwin_status_t rtostwin_history_publish(const rtostwin_event_t *event, uint32_t epoch);
rtostwin_status_t rtostwin_history_read(const uint8_t id[20], uint32_t fingerprint, rtostwin_history_snapshot_t *out);
#endif

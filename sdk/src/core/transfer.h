#ifndef RTOSTWIN_TRANSFER_H
#define RTOSTWIN_TRANSFER_H
#include <rtostwin/types.h>

/* Internal single-consumer interface. Lifecycle/queue/send are task-only;
 * completion may run in an ordinary IRQ. Call reset/owned under port lock. */
void rtostwin_transfer_reset(void);
bool rtostwin_transfer_owned(void);
/* Includes READY spans and, for flight, unprocessed failures; caller holds lock. */
bool rtostwin_transfer_quiescent(void);
/* Atomically consume notification of one or more failed completions. */
bool rtostwin_transfer_take_failure(void);
/* Reserve one static slot, build unmasked, then publish or abort. Only the
 * serialized task consumer may use these functions; no pointer survives commit. */
rtostwin_status_t rtostwin_transfer_begin(uint8_t **out, size_t *capacity);
rtostwin_status_t rtostwin_transfer_commit(uint16_t length, uint16_t records);
rtostwin_status_t rtostwin_transfer_commit_running(uint16_t length, uint16_t records);
void rtostwin_transfer_abort(void);
rtostwin_status_t rtostwin_transfer_queue(const uint8_t *data, size_t length, uint16_t records);
rtostwin_status_t rtostwin_transfer_send(void);
rtostwin_status_t rtostwin_transfer_send_bytes(uint16_t *accepted_bytes, bool *attempted);
#endif

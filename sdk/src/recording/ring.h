#ifndef RTOSTWIN_RING_H
#define RTOSTWIN_RING_H
#include <rtostwin/types.h>

#define RTOSTWIN_EVENT_FLAG_ISR 1u
typedef struct {
    uint64_t timestamp;
    uint32_t sequence;
    uint16_t id, flags;
    uint32_t arg0, arg1;
} rtostwin_event_t;
typedef char rtostwin_event_slot_is_24_bytes[(sizeof(rtostwin_event_t) == 24u) ? 1 : -1];

void rtostwin_ring_reset(void);
uint16_t rtostwin_ring_count(void);
rtostwin_status_t rtostwin_ring_publish(const rtostwin_event_t *event);
rtostwin_status_t rtostwin_ring_publish_epoch(const rtostwin_event_t *event, uint32_t epoch);
rtostwin_status_t rtostwin_ring_peek_epoch(uint16_t offset, rtostwin_event_t *out, uint32_t *epoch);
rtostwin_status_t rtostwin_ring_peek(rtostwin_event_t *out);
rtostwin_status_t rtostwin_ring_peek_at(uint16_t offset, rtostwin_event_t *out);
rtostwin_status_t rtostwin_ring_consume(uint16_t count);
void rtostwin_recorder_reset(void);
#endif

#ifndef RTOSTWIN_V2_H
#define RTOSTWIN_V2_H
#include "recording/ring.h"

enum { RTOSTWIN_V2_SESSION=1, RTOSTWIN_V2_METADATA, RTOSTWIN_V2_EVENTS,
       RTOSTWIN_V2_HEALTH, RTOSTWIN_V2_LOSS, RTOSTWIN_V2_TRIGGER, RTOSTWIN_V2_PANIC };
typedef struct {
    uint16_t capabilities;
    uint32_t epoch, frequency_hz, resolution_ticks, categories;
    uint16_t record_capacity, frame_capacity;
    uint32_t clock_reason;
} rtostwin_v2_session_t;
typedef struct {
    uint8_t firmware_id[20], sdk_id[32];
    uint32_t fingerprint;
    uint8_t word_bytes, endian;
} rtostwin_v2_build_t;
typedef struct {
    uint16_t flags;
    uint32_t dropped, overwritten, failed_frames, failed_records, last_sequence;
} rtostwin_v2_loss_t;

/* All encoders return bytes written, or zero on invalid input/insufficient
 * capacity. The caller owns storage. These helpers never lock or call a port. */
uint16_t rtostwin_v2_crc16(const uint8_t *data, size_t length);
uint16_t rtostwin_v2_frame(uint8_t *out, size_t capacity, uint8_t type,
                         uint32_t session, uint32_t sequence, uint64_t timestamp,
                         const uint8_t *payload, size_t payload_bytes);
uint16_t rtostwin_v2_session(uint8_t *out, size_t capacity, const rtostwin_v2_session_t *value);
uint16_t rtostwin_v2_events(uint8_t *out, size_t capacity, const rtostwin_event_t *events, uint16_t count);
uint16_t rtostwin_v2_events_schema(uint8_t *out, size_t capacity, const rtostwin_event_t *events, uint16_t count, uint16_t schema);
uint16_t rtostwin_v2_event_schema(uint8_t *out, size_t capacity, const rtostwin_event_t *event, uint16_t schema);
uint16_t rtostwin_v2_build_schema(uint8_t *out, size_t capacity, const rtostwin_v2_build_t *value, uint16_t schema);
uint16_t rtostwin_v2_event(uint8_t *out, size_t capacity, const rtostwin_event_t *event);
uint16_t rtostwin_v2_build(uint8_t *out, size_t capacity, const rtostwin_v2_build_t *value);
/* kind=0 for HEALTH/PANIC, 1/2 for BUILD/OBJECT_MAP metadata. */
uint16_t rtostwin_v2_chunk(uint8_t *out, size_t capacity, uint8_t kind,
                         uint32_t transaction, uint16_t index, uint16_t count,
                         uint32_t total_bytes, const uint8_t *data, size_t bytes);
uint16_t rtostwin_v2_loss(uint8_t *out, size_t capacity, const rtostwin_v2_loss_t *value);
void rtostwin_v2_put16(uint8_t *out, uint16_t value);
void rtostwin_v2_put32(uint8_t *out, uint32_t value);
void rtostwin_v2_put64(uint8_t *out, uint64_t value);
#endif

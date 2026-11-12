#ifndef RTOSTWIN_SPI_RECEIVER_H
#define RTOSTWIN_SPI_RECEIVER_H
#include <rtostwin/types.h>
#ifndef RTOSTWIN_SPI_CAPTURE_BYTES
#define RTOSTWIN_SPI_CAPTURE_BYTES 128u
#endif
#if RTOSTWIN_SPI_CAPTURE_BYTES < 1 || RTOSTWIN_SPI_CAPTURE_BYTES > 65535
#error "SPI peer capacity must fit the wire length"
#endif
typedef struct {
    uint8_t data[RTOSTWIN_SPI_CAPTURE_BYTES];
    uint16_t length;
} rtostwin_spi_capture_slot_t;
typedef struct {
    rtostwin_spi_capture_slot_t slots[2];
    uint32_t received, token;
    uint32_t accepted, rejected, aborted, exported, export_failed;
    uint16_t length, crc, received_crc;
    uint8_t read, write, count;
    bool selected, reserved, invalid, exporting, done, accept;
} rtostwin_spi_receiver_t;
typedef struct {
    const uint8_t *data;
    uint16_t length;
    uint32_t token;
} rtostwin_spi_span_t;

/* Reference capture-peer core, not an SDK SPI target port. Caller serializes
 * task/IRQ access; byte/end/begin steps are bounded. Initialize only at startup
 * or after CS, receive DMA and export readers have all been quiesced. */
rtostwin_status_t rtostwin_spi_receiver_init(rtostwin_spi_receiver_t *peer);
bool rtostwin_spi_receiver_ready(const rtostwin_spi_receiver_t *peer);
rtostwin_status_t rtostwin_spi_receiver_begin(rtostwin_spi_receiver_t *peer);
void rtostwin_spi_receiver_byte(rtostwin_spi_receiver_t *peer, uint8_t byte);
/* Mark the selected transaction invalid after a peripheral overrun or other
 * receive error. The caller still ends it at the observed CS rising edge. */
void rtostwin_spi_receiver_invalidate(rtostwin_spi_receiver_t *peer);
rtostwin_status_t rtostwin_spi_receiver_end(rtostwin_spi_receiver_t *peer);
/* Peek owns the whole immutable raw frame. Complete only when every exporter
 * has stopped reading. Failure retains it for retry and increments a counter. */
rtostwin_status_t rtostwin_spi_receiver_peek(rtostwin_spi_receiver_t *peer, rtostwin_spi_span_t *out);
rtostwin_status_t rtostwin_spi_receiver_complete(rtostwin_spi_receiver_t *peer, uint32_t token, bool success);
#endif

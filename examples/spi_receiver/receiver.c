#include "receiver.h"
#include <rtostwin/spi_wire.h>
#include <string.h>

static void increment(uint32_t *counter) { if (*counter != UINT32_MAX) ++*counter; }

rtostwin_status_t rtostwin_spi_receiver_init(rtostwin_spi_receiver_t *peer)
{
    if (peer == NULL) return RTOSTWIN_STATUS_INVALID;
    memset(peer, 0, sizeof(*peer));
    return RTOSTWIN_STATUS_OK;
}
bool rtostwin_spi_receiver_ready(const rtostwin_spi_receiver_t *peer)
{ return peer != NULL && !peer->selected && peer->count < 2u; }

rtostwin_status_t rtostwin_spi_receiver_begin(rtostwin_spi_receiver_t *peer)
{
    if (peer == NULL) return RTOSTWIN_STATUS_INVALID;
    if (peer->selected) return RTOSTWIN_STATUS_BUSY;
    peer->reserved = peer->count < 2u;
    peer->invalid = !peer->reserved;
    peer->selected = true;
    peer->received = 0u; peer->length = 0u; peer->received_crc = 0u;
    peer->crc = 0xffffu;
    peer->done = false; peer->accept = false;
    return peer->reserved ? RTOSTWIN_STATUS_OK : RTOSTWIN_STATUS_BUSY;
}

void rtostwin_spi_receiver_byte(rtostwin_spi_receiver_t *peer, uint8_t byte)
{
    uint32_t offset;
    if (peer == NULL || !peer->selected) return;
    offset = peer->received;
    if (peer->received < (uint32_t)RTOSTWIN_SPI_CAPTURE_BYTES + 5u) ++peer->received;
    if (peer->invalid) return;
    if (offset < 2u) {
        peer->length |= (uint16_t)((uint16_t)byte << (8u * offset));
        peer->crc = rtostwin_spi_crc16(peer->crc, &byte, 1u);
        if (offset == 1u) {
            if (peer->length == 0u) peer->invalid = true;
#if RTOSTWIN_SPI_CAPTURE_BYTES < 65535
            if (peer->length > RTOSTWIN_SPI_CAPTURE_BYTES) peer->invalid = true;
#endif
        }
    } else if (offset < (uint32_t)peer->length + 2u) {
        peer->slots[peer->write].data[offset - 2u] = byte;
        peer->crc = rtostwin_spi_crc16(peer->crc, &byte, 1u);
    } else if (offset < (uint32_t)peer->length + 4u) {
        peer->received_crc |= (uint16_t)((uint16_t)byte << (8u * (offset - peer->length - 2u)));
    } else peer->invalid = true;
}

void rtostwin_spi_receiver_invalidate(rtostwin_spi_receiver_t *peer)
{
    if (peer != NULL && peer->selected) peer->invalid = true;
}

rtostwin_status_t rtostwin_spi_receiver_end(rtostwin_spi_receiver_t *peer)
{
    bool valid;
    if (peer == NULL) return RTOSTWIN_STATUS_INVALID;
    if (!peer->selected) return RTOSTWIN_STATUS_NOT_READY;
    valid = peer->reserved && !peer->invalid && peer->received == (uint32_t)peer->length + 4u &&
        peer->received_crc == peer->crc;
    peer->selected = false;
    if (valid) {
        peer->slots[peer->write].length = peer->length;
        peer->write ^= 1u;
        ++peer->count;
        increment(&peer->accepted);
    } else {
        increment(&peer->rejected);
        if (peer->received < (uint32_t)peer->length + 4u) increment(&peer->aborted);
    }
    peer->accept = valid;
    peer->done = true; /* Board sets ACCEPT before publishing DONE to controller. */
    return valid ? RTOSTWIN_STATUS_OK : RTOSTWIN_STATUS_INVALID;
}

rtostwin_status_t rtostwin_spi_receiver_peek(rtostwin_spi_receiver_t *peer, rtostwin_spi_span_t *out)
{
    if (peer == NULL || out == NULL) return RTOSTWIN_STATUS_INVALID;
    if (peer->exporting) return RTOSTWIN_STATUS_BUSY;
    if (peer->count == 0u) return RTOSTWIN_STATUS_NOT_READY;
    if (peer->token == UINT32_MAX) return RTOSTWIN_STATUS_FULL;
    out->token = ++peer->token;
    out->data = peer->slots[peer->read].data;
    out->length = peer->slots[peer->read].length;
    peer->exporting = true;
    return RTOSTWIN_STATUS_OK;
}

rtostwin_status_t rtostwin_spi_receiver_complete(rtostwin_spi_receiver_t *peer, uint32_t token, bool success)
{
    if (peer == NULL || token == 0u) return RTOSTWIN_STATUS_INVALID;
    if (!peer->exporting) return RTOSTWIN_STATUS_NOT_READY;
    if (token != peer->token) return RTOSTWIN_STATUS_INVALID;
    if (success) {
        peer->read ^= 1u;
        --peer->count;
        increment(&peer->exported);
    } else increment(&peer->export_failed);
    peer->exporting = false;
    return RTOSTWIN_STATUS_OK;
}

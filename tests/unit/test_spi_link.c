#include <assert.h>
#include <string.h>
#include <rtostwin/spi_wire.h>
#include "receiver.h"

static rtostwin_spi_receiver_t peer;
static const uint8_t frame[] = {0xaau, 0x56u, 0x10u, 0x20u};
static uint8_t wire[sizeof(frame) + 4u];
static void feed(size_t n)
{
    size_t i;
    for (i = 0u; i < n; ++i) rtostwin_spi_receiver_byte(&peer, wire[i]);
}
static void accept(void)
{
    assert(rtostwin_spi_receiver_ready(&peer));
    assert(rtostwin_spi_receiver_begin(&peer) == RTOSTWIN_STATUS_OK);
    assert(!rtostwin_spi_receiver_ready(&peer) && !peer.done);
    feed(sizeof(wire));
    assert(rtostwin_spi_receiver_end(&peer) == RTOSTWIN_STATUS_OK);
    assert(peer.done && peer.accept);
}
int main(void)
{
    rtostwin_spi_span_t out;
    uint32_t old;
    size_t i;
    uint16_t crc;
    assert(rtostwin_spi_crc16(0xffffu, (const uint8_t *)"123456789", 9u) == 0x29b1u);
    wire[0] = sizeof(frame); wire[1] = 0u;
    memcpy(wire + 2u, frame, sizeof(frame));
    crc = rtostwin_spi_crc16(0xffffu, wire, sizeof(frame) + 2u);
    wire[sizeof(wire) - 2u] = (uint8_t)crc;
    wire[sizeof(wire) - 1u] = (uint8_t)(crc >> 8);
    assert(rtostwin_spi_receiver_init(NULL) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_spi_receiver_init(&peer) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_spi_receiver_peek(&peer, &out) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_spi_receiver_end(&peer) == RTOSTWIN_STATUS_NOT_READY);
    for (i = 0u; i < sizeof(wire); ++i) {
        assert(rtostwin_spi_receiver_begin(&peer) == RTOSTWIN_STATUS_OK);
        feed(i);
        assert(rtostwin_spi_receiver_end(&peer) == RTOSTWIN_STATUS_INVALID);
        assert(peer.done && !peer.accept && peer.count == 0u);
    }
    assert(peer.aborted == sizeof(wire));
    assert(rtostwin_spi_receiver_begin(&peer) == RTOSTWIN_STATUS_OK);
    feed(sizeof(wire)); rtostwin_spi_receiver_byte(&peer, 0u);
    assert(rtostwin_spi_receiver_end(&peer) == RTOSTWIN_STATUS_INVALID);
    wire[sizeof(wire) - 1u] ^= 1u;
    assert(rtostwin_spi_receiver_begin(&peer) == RTOSTWIN_STATUS_OK);
    feed(sizeof(wire));
    assert(rtostwin_spi_receiver_end(&peer) == RTOSTWIN_STATUS_INVALID);
    wire[sizeof(wire) - 1u] ^= 1u;
    assert(rtostwin_spi_receiver_begin(&peer) == RTOSTWIN_STATUS_OK);
    rtostwin_spi_receiver_byte(&peer, 0xffu); rtostwin_spi_receiver_byte(&peer, 0xffu);
    assert(rtostwin_spi_receiver_end(&peer) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_spi_receiver_begin(&peer) == RTOSTWIN_STATUS_OK);
    rtostwin_spi_receiver_invalidate(&peer);
    feed(sizeof(wire));
    assert(rtostwin_spi_receiver_end(&peer) == RTOSTWIN_STATUS_INVALID);
    assert(!peer.accept && peer.rejected > 0u);
    accept(); accept();
    assert(!rtostwin_spi_receiver_ready(&peer) && peer.accepted == 2u && peer.count == 2u);
    assert(rtostwin_spi_receiver_begin(&peer) == RTOSTWIN_STATUS_BUSY);
    feed(sizeof(wire));
    assert(rtostwin_spi_receiver_end(&peer) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_spi_receiver_peek(&peer, &out) == RTOSTWIN_STATUS_OK);
    old = out.token;
    assert(out.length == sizeof(frame) && memcmp(out.data, frame, sizeof(frame)) == 0);
    assert(rtostwin_spi_receiver_peek(&peer, &out) == RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_spi_receiver_complete(&peer, old, false) == RTOSTWIN_STATUS_OK);
    assert(peer.count == 2u && peer.export_failed == 1u && peer.exported == 0u);
    assert(rtostwin_spi_receiver_peek(&peer, &out) == RTOSTWIN_STATUS_OK && out.token > old);
    assert(rtostwin_spi_receiver_complete(&peer, old, true) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_spi_receiver_complete(&peer, out.token, true) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_spi_receiver_complete(&peer, out.token, true) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_spi_receiver_ready(&peer) && peer.count == 1u);
    accept();
    assert(rtostwin_spi_receiver_peek(&peer, &out) == RTOSTWIN_STATUS_OK);
    assert(memcmp(out.data, frame, sizeof(frame)) == 0);
    assert(rtostwin_spi_receiver_complete(&peer, out.token, true) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_spi_receiver_peek(&peer, &out) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_spi_receiver_complete(&peer, out.token, true) == RTOSTWIN_STATUS_OK);
    assert(peer.count == 0u && peer.exported == 3u && peer.accepted == 3u);
    accept();
    assert(rtostwin_spi_receiver_peek(&peer, &out) == RTOSTWIN_STATUS_OK);
    old = out.token;
    wire[2] ^= 1u;
    crc = rtostwin_spi_crc16(0xffffu, wire, sizeof(frame) + 2u);
    wire[sizeof(wire) - 2u] = (uint8_t)crc;
    wire[sizeof(wire) - 1u] = (uint8_t)(crc >> 8);
    accept(); /* Receive into the other slot while exporter owns this one. */
    assert(memcmp(out.data, frame, sizeof(frame)) == 0);
    assert(rtostwin_spi_receiver_complete(&peer, old, true) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_spi_receiver_peek(&peer, &out) == RTOSTWIN_STATUS_OK);
    assert(out.data[0] == (uint8_t)(frame[0] ^ 1u));
    assert(rtostwin_spi_receiver_complete(&peer, out.token, true) == RTOSTWIN_STATUS_OK);
    accept();
    peer.token = UINT32_MAX;
    assert(rtostwin_spi_receiver_peek(&peer, &out) == RTOSTWIN_STATUS_FULL && peer.count == 1u);
    return 0;
}

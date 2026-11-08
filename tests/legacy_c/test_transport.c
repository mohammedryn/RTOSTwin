#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include "transport.h"

static const uint8_t *dma_bytes;
static bool refuse;
static bool inline_completion;
void stm32_uart_init(void) {}
int stm32_uart_send_dma(const uint8_t *data, uint16_t length)
{
    (void)length;
    if (refuse) return -1;
    dma_bytes = data;
    if (inline_completion) transport_tx_complete(true);
    return 0;
}

int main(void)
{
    uint8_t frame[] = {0xaa, 0x55, 0x01, 0x02};
    const uint8_t expected[] = {0xaa, 0x55, 0x01, 0x02};
    transport_init();
    assert(transport_send(frame, sizeof(frame)) == 0);
    frame[0] = 0xff;
    assert(memcmp(dma_bytes, expected, sizeof(expected)) == 0);
    assert(transport_is_busy());
    assert(transport_send(frame, sizeof(frame)) == -1);
    transport_init();
    assert(transport_is_busy());
    assert(memcmp(dma_bytes, expected, sizeof(expected)) == 0);
    transport_tx_complete(false);
    assert(!transport_is_busy());
    assert(transport_get_drop_count() == 1u);
    assert(transport_get_error_count() == 1u);
    transport_tx_complete(false);
    assert(transport_get_error_count() == 1u);
    refuse = true;
    assert(transport_send(frame, sizeof(frame)) == -1);
    assert(!transport_is_busy());
    assert(transport_get_drop_count() == 2u);
    refuse = false;
    inline_completion = true;
    assert(transport_send(frame, sizeof(frame)) == 0);
    assert(!transport_is_busy());
    assert(transport_send(NULL, 1u) == -1);
    assert(transport_send(frame, 0u) == -1);
    return 0;
}

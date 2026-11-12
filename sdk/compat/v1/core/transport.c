/**
 * @file transport.c
 * @brief Implementation of the transport layer.
 */

#include "transport.h"
#include <stddef.h>
#include <string.h>
#include "wire_format.h"

/* 
 * These functions are implemented in the hardware-specific 
 * layer (agent/hal/stm32/uart_dma.c). 
 */
extern int  stm32_uart_send_dma(const uint8_t *data, uint16_t len);
extern void stm32_uart_init(void);

static volatile uint32_t s_tx_drop_count = 0;
static volatile uint32_t s_tx_error_count;
static volatile bool s_in_flight;
static uint8_t s_tx_buffer[WF_MAX_PACKET_SIZE];

void transport_init(void) {
    if (s_in_flight) {
        return; /* Reinitialization cannot revoke a driver's ownership. */
    }
    s_tx_drop_count = 0;
    s_tx_error_count = 0;
    stm32_uart_init();
}

int transport_send(const uint8_t *packet, uint16_t len) {
    if (packet == NULL || len == 0 || len > sizeof(s_tx_buffer)) {
        return -1;
    }

    if (s_in_flight) {
        if (s_tx_drop_count != UINT32_MAX) s_tx_drop_count++;
        return -1;
    }
    memcpy(s_tx_buffer, packet, len);
    /* Set ownership before starting: a copied backend may complete inline. */
    s_in_flight = true;

    /* 
     * Attempt to initiate a DMA transfer.
     * stm32_uart_send_dma returns 0 on success, non-zero if busy.
     */
    if (stm32_uart_send_dma(s_tx_buffer, len) != 0) {
        s_in_flight = false; /* A refused start takes no ownership. */
        if (s_tx_drop_count != UINT32_MAX) s_tx_drop_count++;
        return -1;
    }

    return 0;
}

uint32_t transport_get_drop_count(void) {
    return s_tx_drop_count;
}

void transport_tx_complete(bool success)
{
    if (!s_in_flight) return;
    if (!success && s_tx_error_count != UINT32_MAX) s_tx_error_count++;
    s_in_flight = false;
}

bool transport_is_busy(void) { return s_in_flight; }
uint32_t transport_get_error_count(void) { return s_tx_error_count; }

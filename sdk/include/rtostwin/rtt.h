#ifndef RTOSTWIN_RTT_H
#define RTOSTWIN_RTT_H
#include <rtostwin/types.h>
#ifdef __cplusplus
extern "C" {
#endif
#define RTOSTWIN_RTT_ABI_VERSION 1u
typedef struct {
    uint16_t abi_version;
    uint16_t struct_size;
    uint32_t channel;
    uint8_t *buffer;
    uint32_t buffer_bytes;
    const char *name;
} rtostwin_rtt_config_t;
#define RTOSTWIN_RTT_CONFIG_INIT { RTOSTWIN_RTT_ABI_VERSION, \
    sizeof(rtostwin_rtt_config_t), 1u, NULL, 0u, "RTOSTwin" }

/* Once at task/main-loop startup, before polling. Reserve a dedicated nonzero
 * SEGGER up-channel and static buffer/name for the entire run. Successful
 * configuration cannot be replaced: unread probe bytes must not be discarded.
 * The ring needs at least RTOSTWIN_FRAME_BYTES+1 bytes. No other writer, flag
 * changes, reconfiguration or SEGGER_RTT_Init may touch this channel afterward. */
rtostwin_status_t rtostwin_rtt_configure(const rtostwin_rtt_config_t *config);
/* Application-port TX binding. Complete nonblocking copy or BUSY, never trim.
 * OK completes the core span inline after copying into RTT memory. This says
 * nothing about debugger/host receipt. Task/poll only, no IRQ or fault writers. */
rtostwin_status_t rtostwin_rtt_tx_start(const uint8_t *data, size_t length);
#ifdef __cplusplus
}
#endif
#endif

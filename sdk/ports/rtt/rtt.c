#include <limits.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
#include <rtostwin/rtt.h>
#include "SEGGER_RTT.h"

typedef enum { UNCONFIGURED, CONFIGURING, READY, WRITING } rtt_state_t;
static rtt_state_t s_state;
static unsigned s_channel;

rtostwin_status_t rtostwin_rtt_configure(const rtostwin_rtt_config_t *config)
{
    uint32_t saved;
    int result;
    if (config == NULL) return RTOSTWIN_STATUS_INVALID;
    if (config->abi_version != RTOSTWIN_RTT_ABI_VERSION ||
        config->struct_size < sizeof(*config)) return RTOSTWIN_STATUS_CONFIG_MISMATCH;
    if (config->buffer == NULL || config->name == NULL || config->channel == 0u ||
        config->channel >= SEGGER_RTT_MAX_NUM_UP_BUFFERS || config->channel > UINT_MAX ||
        config->buffer_bytes <= RTOSTWIN_FRAME_BYTES || config->buffer_bytes > UINT_MAX)
        return RTOSTWIN_STATUS_INVALID;
    saved = rtostwin_port_lock();
    if (s_state != UNCONFIGURED) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_BUSY;
    }
    s_state = CONFIGURING;
    rtostwin_port_unlock(saved);
    result = SEGGER_RTT_ConfigUpBuffer((unsigned)config->channel, config->name,
        config->buffer, (unsigned)config->buffer_bytes, SEGGER_RTT_MODE_NO_BLOCK_SKIP);
    saved = rtostwin_port_lock();
    if (result >= 0) s_channel = (unsigned)config->channel;
    s_state = result >= 0 ? READY : UNCONFIGURED;
    rtostwin_port_unlock(saved);
    return result >= 0 ? RTOSTWIN_STATUS_OK : RTOSTWIN_STATUS_NOT_READY;
}

rtostwin_status_t rtostwin_rtt_tx_start(const uint8_t *data, size_t length)
{
    uint32_t saved;
    unsigned result, channel;
    if (data == NULL || length == 0u || length > RTOSTWIN_FRAME_BYTES || length > UINT_MAX)
        return RTOSTWIN_STATUS_INVALID;
    saved = rtostwin_port_lock();
    if (s_state == UNCONFIGURED) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    if (s_state != READY) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_BUSY;
    }
    s_state = WRITING;
    channel = s_channel;
    rtostwin_port_unlock(saved);
    /* Exclusive producer, including against IRQs: do not mask the frame copy.
     * Official API returns 1 for the whole copy, 0 for no copy (not byte count). */
    result = SEGGER_RTT_WriteSkipNoLock(channel, data, (unsigned)length);
    if (result == 1u) rtostwin_tx_complete(true);
    saved = rtostwin_port_lock();
    s_state = READY;
    rtostwin_port_unlock(saved);
    return result == 1u ? RTOSTWIN_STATUS_OK :
        result == 0u ? RTOSTWIN_STATUS_BUSY : RTOSTWIN_STATUS_INVALID;
}

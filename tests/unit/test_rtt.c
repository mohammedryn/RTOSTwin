#include <assert.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/rtt.h>
#include "core/transfer.h"
#include "SEGGER_RTT.h"

static uint8_t ring[RTOSTWIN_FRAME_BYTES + 1u], observed[RTOSTWIN_FRAME_BYTES];
static uint32_t depth, configs, writes;
static int config_result = -1;
static unsigned write_result;
static rtostwin_rtt_config_t binding = RTOSTWIN_RTT_CONFIG_INIT;
uint32_t rtostwin_app_lock(void) { return depth++; }
void rtostwin_app_unlock(uint32_t saved) { assert(depth == saved + 1u); depth = saved; }
uint64_t rtostwin_app_time_now(void) { return 100u; }
int SEGGER_RTT_ConfigUpBuffer(unsigned channel, const char *name, void *buffer, unsigned size, unsigned flags)
{
    assert(depth == 0u && channel == 1u && name == binding.name && buffer == ring);
    assert(size == sizeof(ring) && flags == SEGGER_RTT_MODE_NO_BLOCK_SKIP);
    assert(rtostwin_rtt_configure(&binding) == RTOSTWIN_STATUS_BUSY);
    configs++;
    return config_result;
}
unsigned SEGGER_RTT_WriteSkipNoLock(unsigned channel, const void *data, unsigned size)
{
    assert(depth == 0u && channel == 1u && size > 1u);
    assert(rtostwin_rtt_configure(&binding) == RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_rtt_tx_start(data, size) == RTOSTWIN_STATUS_BUSY);
    if (write_result == 1u) memcpy(observed, data, size);
    writes++;
    return write_result;
}
int main(void)
{
    const uint8_t frame[] = {0xaau, 0x56u, 0x12u, 0x34u};
    const rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    rtostwin_rtt_config_t invalid = RTOSTWIN_RTT_CONFIG_INIT;
    rtostwin_stats_t stats;
    assert(rtostwin_rtt_tx_start(frame, sizeof(frame)) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_rtt_configure(NULL) == RTOSTWIN_STATUS_INVALID);
    invalid.abi_version++;
    assert(rtostwin_rtt_configure(&invalid) == RTOSTWIN_STATUS_CONFIG_MISMATCH);
    invalid.abi_version--; invalid.struct_size--;
    assert(rtostwin_rtt_configure(&invalid) == RTOSTWIN_STATUS_CONFIG_MISMATCH);
    assert(rtostwin_rtt_configure(&binding) == RTOSTWIN_STATUS_INVALID);
    binding.buffer = ring; binding.buffer_bytes = sizeof(ring);
    invalid = binding; invalid.channel = 0u;
    assert(rtostwin_rtt_configure(&invalid) == RTOSTWIN_STATUS_INVALID);
    invalid.channel = SEGGER_RTT_MAX_NUM_UP_BUFFERS;
    assert(rtostwin_rtt_configure(&invalid) == RTOSTWIN_STATUS_INVALID);
    invalid = binding; invalid.buffer_bytes = RTOSTWIN_FRAME_BYTES;
    assert(rtostwin_rtt_configure(&invalid) == RTOSTWIN_STATUS_INVALID);
    assert(configs == 0u);
    assert(rtostwin_rtt_configure(&binding) == RTOSTWIN_STATUS_NOT_READY);
    assert(configs == 1u);
    config_result = 0;
    assert(rtostwin_rtt_configure(&binding) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_rtt_configure(&binding) == RTOSTWIN_STATUS_BUSY);
    assert(configs == 2u);
    assert(rtostwin_rtt_tx_start(NULL, 1u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_rtt_tx_start(frame, 0u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_rtt_tx_start(frame, RTOSTWIN_FRAME_BYTES + 1u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 2u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_BUSY);
    assert(observed[0] == 0u && writes == 2u);
    write_result = 1u; /* Official API returns boolean, not bytes copied. */
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    assert(memcmp(frame, observed, sizeof(frame)) == 0 && !rtostwin_transfer_owned());
    rtostwin_get_stats(&stats);
    assert(stats.records_sent == 2u && stats.transport_busy == 2u);
    assert(stats.transport_failed_frames == 0u && writes == 3u && depth == 0u);
    return 0;
}

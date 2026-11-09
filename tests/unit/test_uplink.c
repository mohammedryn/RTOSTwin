#include <assert.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/uplink.h>
#include "core/transfer.h"

static uint32_t depth, calls, token, previous_token, cookie;
static const uint8_t *held;
static uint8_t copied[32];
static uint16_t held_size;
static rtostwin_status_t response;
static bool inline_done, completion_success, inspect_reentry;
static rtostwin_uplink_config_t binding;

uint32_t rtostwin_app_lock(void) { return depth++; }
void rtostwin_app_unlock(uint32_t saved) { assert(depth == saved + 1u); depth = saved; }
uint64_t rtostwin_app_time_now(void) { return 100u; }

static rtostwin_status_t submit(void *context, const uint8_t *data, uint16_t size, uint32_t id)
{
    assert(depth == 0u && context == &cookie && data != NULL && size <= sizeof(copied));
    assert(id != 0u && id > token);
    previous_token = token; token = id; calls++;
    held = data; held_size = size;
    memcpy(copied, data, size);
    if (inspect_reentry) {
        assert(rtostwin_uplink_configure(&binding) == RTOSTWIN_STATUS_BUSY);
        assert(rtostwin_uplink_tx_start(data, size) == RTOSTWIN_STATUS_BUSY);
    }
    if (inline_done)
        assert(rtostwin_uplink_complete(id, completion_success) == RTOSTWIN_STATUS_OK);
    return response;
}

static void setup(uint32_t mode)
{
    const rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    const rtostwin_uplink_config_t initial = RTOSTWIN_UPLINK_CONFIG_INIT;
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK || calls == 0u);
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    binding = initial;
    binding.completion_mode = mode; binding.submit = submit; binding.context = &cookie;
    assert(rtostwin_uplink_configure(&binding) == RTOSTWIN_STATUS_OK);
    response = RTOSTWIN_STATUS_OK; inline_done = false; completion_success = true;
    inspect_reentry = true;
}

int main(void)
{
    const uint8_t frame[] = {0xaau, 0x56u, 0x11u, 0x22u};
    const rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    rtostwin_uplink_config_t invalid = RTOSTWIN_UPLINK_CONFIG_INIT;
    rtostwin_stats_t stats;
    uint32_t before;
    assert(rtostwin_uplink_tx_start(frame, sizeof(frame)) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_uplink_configure(NULL) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_uplink_configure(&invalid) == RTOSTWIN_STATUS_INVALID);
    invalid.submit = submit;
    invalid.abi_version++;
    assert(rtostwin_uplink_configure(&invalid) == RTOSTWIN_STATUS_CONFIG_MISMATCH);
    invalid.abi_version--; invalid.struct_size--;
    assert(rtostwin_uplink_configure(&invalid) == RTOSTWIN_STATUS_CONFIG_MISMATCH);
    invalid.struct_size++; invalid.completion_mode = 0u;
    assert(rtostwin_uplink_configure(&invalid) == RTOSTWIN_STATUS_INVALID);

    setup(RTOSTWIN_UPLINK_COPY);
    assert(rtostwin_uplink_tx_start(NULL, 1u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_uplink_tx_start(frame, 0u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_uplink_tx_start(frame, RTOSTWIN_FRAME_BYTES + 1u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    before = calls;
#if (RTOSTWIN_COMPILED_CATEGORIES & RTOSTWIN_CATEGORY_APPLICATION) != 0u
    assert(rtostwin_record(0x8000u, 1u, 2u) == RTOSTWIN_STATUS_NOT_READY); /* Unknown clock. */
#else
    assert(rtostwin_record(0x8000u, 1u, 2u) == RTOSTWIN_STATUS_OK); /* Intentional filtering. */
#endif
    assert(calls == before); /* Recording cannot invoke an uplink. */
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 2u) == RTOSTWIN_STATUS_OK);
    response = RTOSTWIN_STATUS_BUSY;
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_BUSY);
    assert(held_size == sizeof(frame) && memcmp(copied, frame, sizeof(frame)) == 0);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_BUSY);
    response = RTOSTWIN_STATUS_OK;
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    rtostwin_get_stats(&stats);
    assert(stats.records_sent == 2u && !rtostwin_transfer_owned());
    assert(rtostwin_uplink_complete(token, true) == RTOSTWIN_STATUS_NOT_READY);

    setup(RTOSTWIN_UPLINK_DEFERRED);
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 3u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_stop() == RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_uplink_configure(&binding) == RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_uplink_complete(previous_token, true) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_transfer_owned() && memcmp(held, frame, sizeof(frame)) == 0);
    assert(rtostwin_uplink_complete(token, true) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_uplink_complete(token, true) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 1u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_uplink_complete(previous_token, true) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_transfer_owned());
    assert(rtostwin_uplink_complete(token, false) == RTOSTWIN_STATUS_OK);
    rtostwin_get_stats(&stats);
    assert(stats.records_sent == 3u && stats.transport_failed_frames == 1u && stats.transport_failed_records == 1u);

    setup(RTOSTWIN_UPLINK_DEFERRED);
    inline_done = true; completion_success = false;
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 1u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    assert(!rtostwin_transfer_owned());
    rtostwin_get_stats(&stats);
    assert(stats.transport_failed_frames == 1u);

    setup(RTOSTWIN_UPLINK_DEFERRED);
    inline_done = true; response = RTOSTWIN_STATUS_BUSY;
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 1u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_INVALID); /* Refusal cannot also complete. */
    rtostwin_get_stats(&stats);
    assert(stats.records_sent == 0u && stats.transport_failed_frames == 0u);
    inline_done = false; response = RTOSTWIN_STATUS_OK;
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    assert(memcmp(copied, frame, sizeof(frame)) == 0);
    assert(rtostwin_uplink_complete(token, true) == RTOSTWIN_STATUS_OK);
    assert(depth == 0u);
    return 0;
}

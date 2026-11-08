#include <assert.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include "transfer.h"
#include "fakes/fake_port.h"

static void test_lifecycle_and_configuration(void)
{
    rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    rtostwin_config_t bad = config;
    rtostwin_stats_t stats;
    assert(rtostwin_start() == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_stop() == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_init(NULL) == RTOSTWIN_STATUS_INVALID);
    bad.abi_version++;
    assert(rtostwin_init(&bad) == RTOSTWIN_STATUS_CONFIG_MISMATCH);
    bad = config; bad.struct_size--;
    assert(rtostwin_init(&bad) == RTOSTWIN_STATUS_CONFIG_MISMATCH);
    bad = config; bad.config_fingerprint ^= 1u;
    assert(rtostwin_init(&bad) == RTOSTWIN_STATUS_CONFIG_MISMATCH);
    bad = config; bad.enabled_categories = ~RTOSTWIN_COMPILED_CATEGORIES;
    assert(rtostwin_init(&bad) == RTOSTWIN_STATUS_UNSUPPORTED);
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    rtostwin_get_stats(NULL);
    rtostwin_get_stats(&stats);
    assert(stats.transport_failed_frames == 0u);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK);
}

static void test_transfer_lifetime_and_safe_stop(void)
{
    rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    const uint8_t expected[] = {1u,2u,3u,4u};
    uint8_t frame[] = {1u,2u,3u,4u};
    rtostwin_stats_t stats;
    fake_port_reset();
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_queue(NULL,1u,1u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_transfer_queue(frame,0u,1u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_transfer_queue(frame,RTOSTWIN_FRAME_BYTES+1u,1u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_transfer_queue(frame,sizeof(frame),1u) == RTOSTWIN_STATUS_OK);
    memset(frame,9,sizeof(frame));
    fake_tx_result = RTOSTWIN_STATUS_BUSY;
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_BUSY);
    assert(!rtostwin_transfer_owned());
    fake_tx_result = RTOSTWIN_STATUS_OK;
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    assert(memcmp(fake_tx_data,expected,sizeof(expected)) == 0);
    assert(fake_tx_size == sizeof(expected));
    assert(rtostwin_stop() == RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_BUSY);
    assert(memcmp(fake_tx_data,expected,sizeof(expected)) == 0);
    rtostwin_tx_complete(false);
    rtostwin_tx_complete(false); /* duplicate notification cannot count twice */
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK);
    rtostwin_get_stats(&stats);
    assert(stats.transport_busy == 1u);
    assert(stats.transport_failed_frames == 1u);
    assert(stats.transport_failed_records == 1u);
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    rtostwin_get_stats(&stats);
    assert(stats.transport_failed_frames == 0u);
}

static void test_synchronous_completion_and_two_slots(void)
{
    rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    const uint8_t a[] = {0xaau}, b[] = {0xbbu};
    rtostwin_stats_t stats;
    fake_port_reset();
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_queue(a,sizeof(a),2u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_queue(b,sizeof(b),3u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_queue(b,sizeof(b),3u) == RTOSTWIN_STATUS_FULL);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_BUSY);
    assert(*fake_tx_data == 0xaau);
    rtostwin_tx_complete(true);
    fake_tx_complete_inline = true;
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    assert(!rtostwin_transfer_owned());
    rtostwin_get_stats(&stats);
    assert(stats.records_sent == 5u);
    assert(stats.transport_failed_frames == 0u);
    assert(fake_lock_depth == 0u);
}

int main(void)
{
    test_lifecycle_and_configuration();
    test_transfer_lifetime_and_safe_stop();
    test_synchronous_completion_and_two_slots();
    return 0;
}

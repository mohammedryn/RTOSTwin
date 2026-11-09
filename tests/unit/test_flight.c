#include <assert.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/flight.h>
#include "recording/ring.h"
#include "core/internal.h"
#include "core/transfer.h"
#include "fakes/fake_port.h"

static rtostwin_flight_info_t info;
static void initialize(void)
{
    const rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    fake_port_reset();
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK || !rtostwin_core_initialized());
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u, RTOSTWIN_CLOCK_REASON_FREQUENCY) == RTOSTWIN_STATUS_OK);
    fake_time_value = 100u;
}
static void record(unsigned value)
{
    fake_time_value++;
    assert(rtostwin_record(0x8000u, value, 0u) == RTOSTWIN_STATUS_OK);
}
static void check_info(uint32_t state, uint16_t retained)
{
    assert(rtostwin_get_flight_info(&info) == RTOSTWIN_STATUS_OK);
    assert(info.state == state && info.retained_records == retained);
}
int main(void)
{
    rtostwin_event_t event, frozen[16];
    rtostwin_stats_t stats, before;
    uint32_t epoch;
    uint16_t i;
    initialize();
    assert(rtostwin_get_flight_info(NULL) == RTOSTWIN_STATUS_INVALID);
    check_info(RTOSTWIN_FLIGHT_ARMED, 0u);
    for (i = 0u; i < 40u; ++i) {
        record(i);
        assert(rtostwin_poll(4u).bytes_submitted == 0u);
    }
    assert(fake_tx_data == NULL && rtostwin_ring_count() == 16u);
    rtostwin_get_stats(&stats);
    assert(stats.history_overwritten == 24u && stats.recorder_dropped == 0u);
    assert(rtostwin_trigger(7u, 16u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_trigger(7u, 4u) == RTOSTWIN_STATUS_OK);
    check_info(RTOSTWIN_FLIGHT_POST_TRIGGER, 12u);
    assert(info.pre_records == 11u && info.post_target == 4u && info.post_captured == 0u);
    assert(rtostwin_trigger(8u, 0u) == RTOSTWIN_STATUS_BUSY);
    for (i = 0u; i < 4u; ++i) record(100u + i);
    check_info(RTOSTWIN_FLIGHT_FROZEN, 16u);
    for (i = 0u; i < 16u; ++i) {
        assert(rtostwin_ring_peek_epoch(i, &frozen[i], &epoch) == RTOSTWIN_STATUS_OK);
        if (i < 11u) assert(frozen[i].arg0 == 29u + i);
        else if (i == 11u) assert(frozen[i].id == 0x4001u && frozen[i].arg0 == 7u && frozen[i].arg1 == frozen[i].sequence);
        else assert(frozen[i].arg0 == 100u + i - 12u);
    }
    rtostwin_get_stats(&before);
    assert(before.history_overwritten == 29u && before.records_written == 45u);
    assert(rtostwin_record(0x8000u, 999u, 0u) == RTOSTWIN_STATUS_NOT_READY);
    rtostwin_get_stats(&stats);
    assert(memcmp(&before, &stats, sizeof(stats)) == 0);
    assert(rtostwin_rearm() == RTOSTWIN_STATUS_BUSY); /* No silent discard of unexported window. */
    fake_tx_result = RTOSTWIN_STATUS_BUSY;
    for (i = 0u; i < 20u; ++i) (void)rtostwin_poll(4u);
    assert(rtostwin_rearm() == RTOSTWIN_STATUS_BUSY); /* READY counts as ownership for rearm. */
    for (i = 0u; i < 16u; ++i) {
        assert(rtostwin_ring_peek_epoch(i, &event, &epoch) == RTOSTWIN_STATUS_OK);
        assert(memcmp(&event, &frozen[i], sizeof(event)) == 0);
    }
    fake_tx_result = RTOSTWIN_STATUS_OK;
    fake_tx_complete_inline = false;
    (void)rtostwin_poll(4u);
    assert(rtostwin_transfer_owned() && rtostwin_rearm() == RTOSTWIN_STATUS_BUSY);
    rtostwin_tx_complete(true);
    fake_tx_complete_inline = true;
    for (i = 0u; i < 100u; ++i) {
        (void)rtostwin_poll(4u);
        assert(rtostwin_get_flight_info(&info) == RTOSTWIN_STATUS_OK);
        if (info.exported_records == 16u && rtostwin_rearm() == RTOSTWIN_STATUS_OK) break;
    }
    assert(i < 100u && rtostwin_ring_count() == 0u);
    check_info(RTOSTWIN_FLIGHT_ARMED, 0u);
    record(1u);
    assert(rtostwin_trigger(9u, 0u) == RTOSTWIN_STATUS_OK);
    check_info(RTOSTWIN_FLIGHT_FROZEN, 2u);
    assert(info.pre_records == 1u && info.post_target == 0u);
    /* Fresh init is allowed only after existing lifecycle ownership clears. */
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK);
    initialize();
    assert(rtostwin_trigger(10u, 15u) == RTOSTWIN_STATUS_OK);
    check_info(RTOSTWIN_FLIGHT_POST_TRIGGER, 1u);
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    for (i = 0u; i < 15u; ++i) record(i);
    check_info(RTOSTWIN_FLIGHT_FROZEN, 16u);
    assert(info.pre_records == 0u && info.post_captured == 15u);
    assert(fake_lock_depth == 0u);
    return 0;
}

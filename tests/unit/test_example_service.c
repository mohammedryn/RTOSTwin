#include <assert.h>
#include <rtostwin/rtostwin.h>
#include "application_service.h"
#include "fakes/fake_port.h"

static void step(void)
{
    fake_time_value += 1000u;
    rtostwin_example_observe();
    assert(fake_lock_depth == 0u);
}

int main(void)
{
    const rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    rtostwin_stats_t stats;
    unsigned i;
    fake_port_reset();
    fake_tx_result = RTOSTWIN_STATUS_UNSUPPORTED;
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u, RTOSTWIN_CLOCK_REASON_FREQUENCY) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);

    step();
    assert(rtostwin_example_record_status == RTOSTWIN_STATUS_OK);
    assert(fake_tx_data == NULL); /* First sample does not invoke service. */
    step();
    assert(rtostwin_example_poll_result.status == RTOSTWIN_STATUS_UNSUPPORTED);
    assert(rtostwin_example_poll_result.bytes_submitted == 0u);
    assert(rtostwin_example_poll_result.records_processed <= 4u);
    assert(fake_tx_data != NULL);

    for (i = 0u; i < 100u; ++i) step();
    rtostwin_get_stats(&stats);
    assert(stats.recorder_dropped > 0u);
    assert(rtostwin_example_record_status == RTOSTWIN_STATUS_FULL);
    assert(rtostwin_example_poll_result.status == RTOSTWIN_STATUS_UNSUPPORTED);

    fake_tx_result = RTOSTWIN_STATUS_BUSY;
    step(); step();
    assert(rtostwin_example_poll_result.status == RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_example_poll_result.bytes_submitted == 0u);

    fake_tx_result = RTOSTWIN_STATUS_OK;
    fake_tx_complete_inline = true;
    for (i = 0u; i < 100u; ++i) {
        step();
        assert(rtostwin_example_poll_result.records_processed <= 4u);
    }
    assert(rtostwin_example_record_status == RTOSTWIN_STATUS_OK);
    assert(rtostwin_example_poll_result.status == RTOSTWIN_STATUS_OK);
    rtostwin_get_stats(&stats);
    assert(stats.records_sent > 0u);
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK);
    return 0;
}

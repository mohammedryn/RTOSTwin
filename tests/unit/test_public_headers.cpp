#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
#include <cassert>

int main()
{
    rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    rtostwin_stats_t stats = {};
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    rtostwin_poll_result_t result = rtostwin_poll(0u);
    assert(result.status == RTOSTWIN_STATUS_OK && result.records_processed == 0u && result.bytes_submitted == 0u);
    rtostwin_get_stats(&stats);
    assert(stats.records_written == 0u);
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK);
}

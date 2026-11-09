#include <assert.h>
#include <stdint.h>
#include <rtostwin/rtostwin.h>
#include "core/clock.c" /* Test-only access to the exhaustion boundary. */
#include "fakes/fake_port.h"
int main(void)
{
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    rtostwin_clock_info_t info;
    rtostwin_stats_t stats;
    fake_port_reset();
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_stop()==RTOSTWIN_STATUS_OK);
    s_clock.epoch=UINT32_MAX;
    assert(rtostwin_start()==RTOSTWIN_STATUS_FULL);
    assert(rtostwin_record(0x8000u,0u,0u)==RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_get_clock_info(&info)==RTOSTWIN_STATUS_OK && info.epoch==UINT32_MAX);
    rtostwin_get_stats(&stats);
    assert(stats.recorder_dropped==0u);
    return 0;
}

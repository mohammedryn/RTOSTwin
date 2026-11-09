#include <assert.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/events.h>
int main(void)
{
    int side_effect=0;
    rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    rtostwin_stats_t stats;
    rtostwin_clock32_t clock;
    uint64_t time;
    RTOSTWIN_EVENT(++side_effect,++side_effect,++side_effect);
    assert(side_effect==0);
    assert(rtostwin_init(NULL)==RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    config.config_fingerprint ^= 1u;
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_CONFIG_MISMATCH);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK && rtostwin_stop()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_record((uint16_t)++side_effect,0,0)==RTOSTWIN_STATUS_UNSUPPORTED && side_effect==1);
    assert(rtostwin_record_isr(0,0,0)==RTOSTWIN_STATUS_UNSUPPORTED);
    assert(rtostwin_poll(1).status==RTOSTWIN_STATUS_UNSUPPORTED);
    assert(rtostwin_isr_enter(0)==RTOSTWIN_STATUS_UNSUPPORTED);
    assert(rtostwin_set_object_map_provider(NULL,NULL)==RTOSTWIN_STATUS_UNSUPPORTED);
    rtostwin_get_stats(&stats); assert(stats.records_written==0);
    assert(rtostwin_clock32_reset(&clock,10)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock32_sample(&clock,3,1,&time)==RTOSTWIN_STATUS_OK && time==3);
    return 0;
}

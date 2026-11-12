#include <assert.h>
#include <rtostwin/clock.h>
#include <rtostwin/rtostwin.h>
#include "fakes/fake_port.h"

int main(void)
{
    rtostwin_clock32_t clock;
    uint64_t value;
    rtostwin_clock_info_t info;
    rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    assert(rtostwin_clock_discontinuity(1000000u,1u) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_clock32_reset(NULL,10u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_clock32_reset(&clock,0u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_clock32_reset(&clock,10u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock32_sample(&clock,0xfffffff0u,100u,&value) == RTOSTWIN_STATUS_OK);
    assert(value == 0xfffffff0u);
    assert(rtostwin_clock32_sample(&clock,0x10u,101u,&value) == RTOSTWIN_STATUS_OK);
    assert(value == UINT64_C(0x100000010));
    /* Raw count is indistinguishable after multiple wraps; independent guard is not. */
    assert(rtostwin_clock32_sample(&clock,0x20u,112u,&value) == RTOSTWIN_STATUS_NOT_READY);
    assert(value == RTOSTWIN_TIME_UNKNOWN);
    /* Repeated samples in one guard interval must still advance the counter. */
    assert(rtostwin_clock32_reset(&clock,10u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock32_sample(&clock,100u,5u,&value) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock32_sample(&clock,200u,5u,&value) == RTOSTWIN_STATUS_OK);
    assert(value == 200u);
    /* Exhaustion must reject both the unknown sentinel and arithmetic wrap. */
    clock.value=UINT64_MAX-2u; clock.last_raw=10u;
    assert(rtostwin_clock32_sample(&clock,11u,5u,&value) == RTOSTWIN_STATUS_OK);
    assert(value == UINT64_MAX-1u);
    assert(rtostwin_clock32_sample(&clock,12u,5u,&value) == RTOSTWIN_STATUS_NOT_READY);
    assert(value == RTOSTWIN_TIME_UNKNOWN);
    assert(rtostwin_clock32_reset(&clock,10u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock32_sample(&clock,10u,5u,&value) == RTOSTWIN_STATUS_OK);
    clock.value=UINT64_MAX-2u;
    assert(rtostwin_clock32_sample(&clock,14u,5u,&value) == RTOSTWIN_STATUS_NOT_READY);
    assert(value == RTOSTWIN_TIME_UNKNOWN);
    assert(rtostwin_clock32_reset(&clock,10u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock32_sample(&clock,0u,RTOSTWIN_TIME_UNKNOWN,&value) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_clock32_sample(&clock,0x21u,113u,&value) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_clock32_reset(&clock,10u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock32_sample(&clock,10u,50u,&value) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock32_sample(&clock,11u,49u,&value) == RTOSTWIN_STATUS_NOT_READY);
    assert(value == RTOSTWIN_TIME_UNKNOWN);
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(0u,1u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_clock_discontinuity(1000000u,RTOSTWIN_CLOCK_REASON_FREQUENCY) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_get_clock_info(&info) == RTOSTWIN_STATUS_OK);
    assert(info.epoch == 1u && info.frequency_hz == 1000000u);
    assert(rtostwin_clock_discontinuity(32768u,RTOSTWIN_CLOCK_REASON_SLEEP) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_get_clock_info(&info) == RTOSTWIN_STATUS_OK);
    assert(info.epoch == 2u && info.frequency_hz == 32768u);
    assert(info.reason == RTOSTWIN_CLOCK_REASON_SLEEP);
    { rtostwin_stats_t stats; rtostwin_get_stats(&stats); assert(stats.clock_discontinuities == 2u); }
    assert(rtostwin_get_clock_info(NULL) == RTOSTWIN_STATUS_INVALID);
    assert(fake_lock_depth == 0u);
    return 0;
}

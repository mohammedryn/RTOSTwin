#include <assert.h>
#include <stdio.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/flight.h>
#include <rtostwin/port.h>
static uint32_t depth;
static bool failed, pending;
uint32_t rtostwin_port_lock(void) { return depth++; }
void rtostwin_port_unlock(uint32_t saved) { assert(depth==saved+1u); depth=saved; }
uint64_t rtostwin_port_time_now(void) { return 100u; }
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data, size_t length)
{
    size_t i;
    rtostwin_flight_info_t info;
    assert(depth==0u);
    assert(rtostwin_get_flight_info(&info)==RTOSTWIN_STATUS_OK);
    if(data[3]==3u && info.exported_records==16u && !failed) {
        failed=pending=true;
    } else {
        for(i=0;i<length;i++) printf("%02x",data[i]);
        puts("");
        rtostwin_tx_complete(true);
    }
    return RTOSTWIN_STATUS_OK;
}
int main(void)
{
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    unsigned i;
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    for(i=0;i<40;i++) assert(rtostwin_record(0x8000u,i,0u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_trigger(7u,0u)==RTOSTWIN_STATUS_OK);
    for(i=0;i<200;i++) {
        (void)rtostwin_poll(1u);
        if(pending) {
            pending=false; rtostwin_tx_complete(false);
            assert(rtostwin_rearm()==RTOSTWIN_STATUS_BUSY);
        }
        if(rtostwin_rearm()==RTOSTWIN_STATUS_OK) break;
    }
    assert(i<200 && failed && depth==0u);
    return 0;
}

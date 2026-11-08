#include <assert.h>
#include <rtostwin/cortex_m_clock.h>
#include <rtostwin/port.h>
static uint32_t mask, raw;
static uint64_t guard;
uint32_t rtostwin_port_lock(void) { uint32_t saved=mask; mask=1u; return saved; }
void rtostwin_port_unlock(uint32_t saved) { assert(mask==1u); mask=saved; }
uint32_t rtostwin_application_counter32(void) { assert(mask==1u); return raw; }
uint64_t rtostwin_application_service_guard(void) { assert(mask==1u); return guard; }
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data,size_t size)
{ (void)data; (void)size; return RTOSTWIN_STATUS_UNSUPPORTED; }
int main(void)
{
    assert(rtostwin_port_time_now()==RTOSTWIN_TIME_UNKNOWN);
    assert(rtostwin_timer_clock_init(0u)==RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_timer_clock_init(10u)==RTOSTWIN_STATUS_OK);
    raw=0xfffffff0u; guard=100u;
    assert(rtostwin_port_time_now()==UINT64_C(0xfffffff0));
    raw=0x10u; guard=101u; mask=1u;
    assert(rtostwin_port_time_now()==UINT64_C(0x100000010));
    assert(mask==1u);
    guard=112u;
    assert(rtostwin_port_time_now()==RTOSTWIN_TIME_UNKNOWN);
    guard=113u;
    assert(rtostwin_port_time_now()==RTOSTWIN_TIME_UNKNOWN);
    assert(rtostwin_timer_clock_init(10u)==RTOSTWIN_STATUS_OK);
    raw=1u; guard=114u;
    assert(rtostwin_port_time_now()==1u);
    return 0;
}

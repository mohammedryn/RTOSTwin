#include <assert.h>
#include <rtostwin/cortex_m_clock.h>
#include <rtostwin/port.h>
#include "fakes/dwt_device.h"
test_dwt_t mock_dwt;
test_debug_t mock_debug;
static uint32_t mask;
static uint64_t guard;
uint32_t rtostwin_port_lock(void) { uint32_t saved=mask; mask=1u; return saved; }
void rtostwin_port_unlock(uint32_t saved) { assert(mask==1u); mask=saved; }
uint64_t rtostwin_application_service_guard(void) { assert(mask==1u); return guard; }
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data,size_t size)
{ (void)data; (void)size; return RTOSTWIN_STATUS_UNSUPPORTED; }
int main(void)
{
    assert(rtostwin_port_time_now()==RTOSTWIN_TIME_UNKNOWN);
    assert(rtostwin_dwt_clock_init(0u)==RTOSTWIN_STATUS_INVALID);
    mock_debug.DEMCR=0u;
    mock_dwt.CTRL=DWT_CTRL_NOCYCCNT_Msk;
    assert(rtostwin_dwt_clock_init(10u)==RTOSTWIN_STATUS_UNSUPPORTED);
    assert((mock_debug.DEMCR&CoreDebug_DEMCR_TRCENA_Msk)!=0u);
    mock_dwt.CTRL=0u; mock_dwt.CYCCNT=0xfffffff0u;
    assert(rtostwin_dwt_clock_init(10u)==RTOSTWIN_STATUS_OK);
    assert(mock_dwt.CYCCNT==0xfffffff0u);
    assert((mock_dwt.CTRL&DWT_CTRL_CYCCNTENA_Msk)!=0u);
    assert((mock_debug.DEMCR&CoreDebug_DEMCR_TRCENA_Msk)!=0u);
    guard=100u;
    assert(rtostwin_port_time_now()==UINT64_C(0xfffffff0));
    guard=101u; mock_dwt.CYCCNT=0x10u;
    assert(rtostwin_port_time_now()==UINT64_C(0x100000010));
    guard=112u;
    assert(rtostwin_port_time_now()==RTOSTWIN_TIME_UNKNOWN);
    return 0;
}

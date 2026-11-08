#include <assert.h>
#include <rtostwin/port.h>
static uint32_t mask;
uint64_t rtostwin_app_time_now(void) { return UINT64_C(0x100000001); }
uint32_t rtostwin_app_lock(void) { uint32_t saved=mask; mask=1u; return saved; }
void rtostwin_app_unlock(uint32_t saved) { mask=saved; }
rtostwin_status_t rtostwin_app_tx_start(const uint8_t *data,size_t length)
{ assert(data!=NULL && length==1u); return RTOSTWIN_STATUS_BUSY; }
int main(void)
{
    uint32_t saved;
    uint8_t data=1u;
    assert(rtostwin_port_time_now()==UINT64_C(0x100000001));
    saved=rtostwin_port_lock(); assert(mask==1u);
    rtostwin_port_unlock(saved); assert(mask==0u);
    assert(rtostwin_port_tx_start(&data,1u)==RTOSTWIN_STATUS_BUSY);
    return 0;
}

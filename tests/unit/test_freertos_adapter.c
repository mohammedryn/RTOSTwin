#include <assert.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin_freertos.h>
static unsigned idle_calls, overflow_calls;
void vApplicationIdleHook(void) { idle_calls++; }
void vApplicationStackOverflowHook(void *task,char *name)
{ (void)task; (void)name; overflow_calls++; }
int main(void)
{
    rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    assert(rtostwin_freertos_attach()==RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_freertos_attach()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_freertos_attach()==RTOSTWIN_STATUS_OK);
    vApplicationIdleHook(); vApplicationStackOverflowHook(0,0);
    assert(idle_calls==1u && overflow_calls==1u);
    return 0;
}

#include <assert.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin_freertos.h>
#include "objects.h"
static unsigned idle_calls, overflow_calls;
void vApplicationIdleHook(void) { idle_calls++; }
void vApplicationStackOverflowHook(void *task,char *name)
{ (void)task; (void)name; overflow_calls++; }
int main(void)
{
    rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    uint32_t token,id,generation, token2,id2,generation2;
    assert(rtostwin_freertos_attach()==RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
#if (RTOSTWIN_COMPILED_CATEGORIES & 10u) != 0u
    assert(rtostwin_freertos_attach()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_objects_create(1u,&token,&id,&generation)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_freertos_attach()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_objects_lookup(token,1u,&id,&generation)==RTOSTWIN_STATUS_OK);
#if RTOSTWIN_OBJECT_CAPACITY > 1
    assert(rtostwin_objects_create(1u,&token2,&id2,&generation2)==RTOSTWIN_STATUS_OK);
    assert(token2!=token && id2!=id);
#else
    assert(rtostwin_objects_create(1u,&token2,&id2,&generation2)==RTOSTWIN_STATUS_FULL);
#endif
    assert(rtostwin_objects_lookup(token,1u,&id,&generation)==RTOSTWIN_STATUS_OK);
#else
    (void)token; (void)id; (void)generation; (void)token2; (void)id2; (void)generation2;
    assert(rtostwin_freertos_attach()==RTOSTWIN_STATUS_OK);
#endif
    vApplicationIdleHook(); vApplicationStackOverflowHook(0,0);
    assert(idle_calls==1u && overflow_calls==1u);
    return 0;
}

#include <assert.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/health.h>
#include <rtostwin_freertos_health.h>
#include "health/health.h"
#include "objects.h"
#include "fakes/fake_port.h"
static uint32_t task_token;
UBaseType_t uxTaskGetTaskNumber(TaskHandle_t handle) { assert(handle==(void *)1); return task_token; }
uint32_t ulTaskGetRunTimeCounter(TaskHandle_t handle) { assert(handle==(void *)1); return 1u; }
static uint64_t total(void *context) { (void)context; return 1u; }
int main(void) {
    rtostwin_config_t config=RTOSTWIN_CONFIG_INIT; rtostwin_health_config_t health=RTOSTWIN_HEALTH_CONFIG_INIT;
    rtostwin_freertos_health_config_t fc=RTOSTWIN_FREERTOS_HEALTH_CONFIG_INIT;
    const rtostwin_health_source_t *source; uint32_t id,gen,words,tx,stack[130]; unsigned i;
    const uint8_t *body; uint16_t len;
    fake_port_reset(); fake_tx_complete_inline=true;
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000u,1u)==RTOSTWIN_STATUS_OK);
    rtostwin_objects_reset(); assert(rtostwin_objects_create(1u,&task_token,&id,&gen)==RTOSTWIN_STATUS_OK);
    fc.counter_epoch=1u; fc.counter_hz=1000u; fc.counter_width=32u; fc.idle_token=task_token; fc.read_total=total;
    assert(rtostwin_freertos_health_init(&fc)==RTOSTWIN_STATUS_OK);
    for(i=0u;i<130u;i++) stack[i]=0xa5u;
    assert(rtostwin_freertos_health_register((void *)1,task_token,stack,130u,0xa5u)==RTOSTWIN_STATUS_OK);
    source=rtostwin_freertos_health_source(); health.source=source; health.sample_period_ms=0u; health.watermark_period_ms=1u;
    assert(rtostwin_health_configure(&health)==RTOSTWIN_STATUS_OK); assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    (void)rtostwin_poll(1u); /* establish context and enumerate */
    assert(source->watermark_step(source->context,id,gen,&words)==RTOSTWIN_STATUS_BUSY); /* first 64 words */
    assert(rtostwin_clock_discontinuity(1000u,2u)==RTOSTWIN_STATUS_OK);
    stack[1]=0u; fake_time_value=1u; (void)rtostwin_poll(1u);
    assert(rtostwin_health_pending(2u,&body,&len,&tx) && len==40u && body[32]==1u);
    for(i=0u;i<130u;i++) stack[i]=0xa5u;
    assert(source->watermark_step(source->context,id,gen,&words)==RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_stop()==RTOSTWIN_STATUS_OK); assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    stack[2]=0u;
    assert(source->watermark_step(source->context,id,gen,&words)==RTOSTWIN_STATUS_OK && words==2u);
    return 0;
}

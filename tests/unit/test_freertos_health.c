#include <assert.h>
#include <rtostwin_freertos_health.h>
#include <rtostwin/port.h>
#include "objects.h"
static uint32_t depth, runtime=40u, task_token, session_generation=1u, runtime_reads;
static uint32_t health_generation=1u, generation_reads, change_during_scan;
uint32_t rtostwin_health_context_generation(void) {
    if(change_during_scan && ++generation_reads==2u) ++health_generation;
    return health_generation;
}
uint32_t rtostwin_protocol_generation(void) { return session_generation; }
uint32_t rtostwin_port_lock(void) { return depth++; }
void rtostwin_port_unlock(uint32_t old) { assert(depth==old+1u); depth=old; }
rtostwin_status_t rtostwin_core_service_enter(void) { return RTOSTWIN_STATUS_OK; }
void rtostwin_core_service_leave(void) {}
bool rtostwin_core_initialized(void) { return true; }
bool rtostwin_core_running(void) { return false; }
UBaseType_t uxTaskGetTaskNumber(TaskHandle_t task) { assert(depth>0u && task==(void *)1); return task_token; }
uint32_t ulTaskGetRunTimeCounter(TaskHandle_t task) { assert(depth>0u && task==(void *)1); ++runtime_reads; return runtime; }
static uint64_t total(void *ctx) { (void)ctx; assert(depth==0u); return 100u; }
int main(void) {
    uint32_t token,id,gen,words=99u,stack[4]={0xa5,0xa5,0,0}; uint16_t count;
    rtostwin_health_identity_t ids[1]; rtostwin_health_task_runtime_t tasks[1]; rtostwin_health_sample_t sample={0};
    rtostwin_freertos_health_config_t cfg=RTOSTWIN_FREERTOS_HEALTH_CONFIG_INIT;
    const rtostwin_health_source_t *source;
    rtostwin_objects_reset(); assert(rtostwin_objects_create(1u,&token,&id,&gen)==RTOSTWIN_STATUS_OK);
    task_token=token; cfg.counter_epoch=1u; cfg.counter_hz=1000u; cfg.counter_width=32u; cfg.idle_token=token; cfg.read_total=total;
    cfg.counter_width=64u;
    assert(rtostwin_freertos_health_init(&cfg)==RTOSTWIN_STATUS_INVALID);
    cfg.counter_width=32u;
    assert(rtostwin_freertos_health_init(&cfg)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_freertos_health_register((void *)1,token,stack,4u,0xa5u)==RTOSTWIN_STATUS_OK);
    source=rtostwin_freertos_health_source();
    assert(source->enumerate(source->context,ids,1u,&count)==RTOSTWIN_STATUS_OK && count==1u && ids[0].id==id && ids[0].generation==gen);
    assert(source->sample(source->context,&sample,tasks,1u,&count)==RTOSTWIN_STATUS_OK && count==1u && sample.idle==40u && sample.total==100u);
    assert(source->watermark_step(source->context,id,gen,&words)==RTOSTWIN_STATUS_OK && words==2u);
    generation_reads=0u; change_during_scan=1u; words=99u;
    assert(source->watermark_step(source->context,id,gen,&words)==RTOSTWIN_STATUS_BUSY && words==0u);
    change_during_scan=0u;
    assert(source->watermark_step(source->context,id,gen,&words)==RTOSTWIN_STATUS_OK && words==2u);
    session_generation=2u; runtime_reads=0u;
    assert(source->sample(source->context,&sample,tasks,1u,&count)==RTOSTWIN_STATUS_BUSY && runtime_reads==0u);
    session_generation=1u;
    assert(rtostwin_objects_remove(token,1u)==RTOSTWIN_STATUS_OK);
    assert(source->sample(source->context,&sample,tasks,1u,&count)==RTOSTWIN_STATUS_BUSY);
    assert(source->watermark_step(source->context,id,gen,&words)!=RTOSTWIN_STATUS_OK);
    session_generation=2u; assert(rtostwin_freertos_health_source()==NULL);
    return 0;
}

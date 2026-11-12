#include <rtostwin_freertos_health.h>
#include <rtostwin/port.h>
#include "objects.h"
#include "core/internal.h"
#include "health/stack.h"
#include "health/health.h"
#include "protocol/metadata.h"
#include <string.h>
#if (RTOSTWIN_COMPILED_CATEGORIES & 16u) != 0u

typedef struct {
    TaskHandle_t handle; uint32_t token, id, generation;
    const volatile uint32_t *stack; uint32_t words, pattern;
} registration_t;
static registration_t s_reg[RTOSTWIN_OBJECT_CAPACITY];
static rtostwin_freertos_health_config_t s_config;
static uint32_t s_version, s_session;
static bool s_initialized;
static rtostwin_health_stack_scan_t s_scan;
static uint32_t s_scan_id, s_scan_generation, s_scan_context;

rtostwin_status_t rtostwin_freertos_health_init(const rtostwin_freertos_health_config_t *config)
{
    uint32_t saved; rtostwin_status_t status;
    if(!config || config->abi_version!=1u || config->struct_size!=sizeof(*config)) return RTOSTWIN_STATUS_CONFIG_MISMATCH;
#if defined(configGENERATE_RUN_TIME_STATS) && configGENERATE_RUN_TIME_STATS == 1
    if(!config->counter_epoch || !config->counter_hz || (config->counter_width!=32u && config->counter_width!=64u) ||
       !config->idle_token || !config->read_total || config->counter_width!=sizeof(configRUN_TIME_COUNTER_TYPE)*8u) return RTOSTWIN_STATUS_INVALID;
#endif
    status=rtostwin_core_service_enter(); if(status!=RTOSTWIN_STATUS_OK) return status;
    saved=rtostwin_port_lock();
    if(rtostwin_core_running()) status=RTOSTWIN_STATUS_BUSY;
    else {
        memset(s_reg,0,sizeof(s_reg)); memset(&s_scan,0,sizeof(s_scan)); s_config=*config;
        s_version=1u; s_session=rtostwin_protocol_generation(); s_scan_id=s_scan_generation=s_scan_context=0u; s_initialized=true;
    }
    rtostwin_port_unlock(saved); rtostwin_core_service_leave(); return status;
}
rtostwin_status_t rtostwin_freertos_health_register(TaskHandle_t handle,uint32_t token,
    const volatile uint32_t *stack,uint32_t words,uint32_t pattern)
{
    uint32_t saved,id,gen; unsigned i,free_slot=RTOSTWIN_OBJECT_CAPACITY;
    if(!handle || !token || (stack==NULL)!=(words==0u) || ((uintptr_t)stack % sizeof(uint32_t))!=0u) return RTOSTWIN_STATUS_INVALID;
    saved=rtostwin_port_lock();
    if(!s_initialized || s_session!=rtostwin_protocol_generation() || rtostwin_objects_lookup(token,1u,&id,&gen)!=RTOSTWIN_STATUS_OK) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_NOT_READY; }
    if(uxTaskGetTaskNumber(handle)!=token) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_INVALID; }
    if(s_version==UINT32_MAX) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_FULL; }
    for(i=0u;i<RTOSTWIN_OBJECT_CAPACITY;i++) {
        uint32_t oldid,oldgen;
        if(s_reg[i].token==token) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_INVALID; }
        if(free_slot==RTOSTWIN_OBJECT_CAPACITY && (!s_reg[i].token || rtostwin_objects_lookup(s_reg[i].token,1u,&oldid,&oldgen)!=RTOSTWIN_STATUS_OK)) free_slot=i;
    }
    if(free_slot==RTOSTWIN_OBJECT_CAPACITY) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_FULL; }
    s_reg[free_slot].handle=handle; s_reg[free_slot].token=token; s_reg[free_slot].id=id; s_reg[free_slot].generation=gen;
    s_reg[free_slot].stack=stack; s_reg[free_slot].words=words; s_reg[free_slot].pattern=pattern; ++s_version;
    rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_OK;
}
rtostwin_status_t rtostwin_freertos_health_counter_epoch(uint32_t epoch)
{
    uint32_t saved=rtostwin_port_lock(); rtostwin_status_t result=RTOSTWIN_STATUS_OK;
    if(!s_initialized || s_session!=rtostwin_protocol_generation()) result=RTOSTWIN_STATUS_NOT_READY;
    else if(epoch<=s_config.counter_epoch) result=RTOSTWIN_STATUS_INVALID;
    else if(s_version==UINT32_MAX) result=RTOSTWIN_STATUS_FULL;
    else { s_config.counter_epoch=epoch; ++s_version; }
    rtostwin_port_unlock(saved); return result;
}
static bool stable(uint32_t object_version,uint32_t registration_version)
{
    uint32_t saved=rtostwin_port_lock(), now=0u;
    bool ok=s_initialized && s_session==rtostwin_protocol_generation() && s_version==registration_version && rtostwin_objects_version(&now)==RTOSTWIN_STATUS_OK && now==object_version;
    rtostwin_port_unlock(saved); return ok;
}
static rtostwin_status_t enumerate(void *context,rtostwin_health_identity_t *out,uint16_t capacity,uint16_t *count)
{
    uint32_t saved, version, registration_version; unsigned i; uint16_t n=0u;
    (void)context;
    if(!out || !count || rtostwin_objects_version(&version)!=RTOSTWIN_STATUS_OK) return RTOSTWIN_STATUS_BUSY;
    saved=rtostwin_port_lock(); registration_version=s_version; rtostwin_port_unlock(saved);
    for(i=0u;i<RTOSTWIN_OBJECT_CAPACITY;i++) {
        registration_t r; uint32_t id,gen; bool live;
        saved=rtostwin_port_lock(); r=s_reg[i]; live=r.token && rtostwin_objects_lookup(r.token,1u,&id,&gen)==RTOSTWIN_STATUS_OK; rtostwin_port_unlock(saved);
        if(live) { if(n==capacity) return RTOSTWIN_STATUS_FULL; out[n].id=id; out[n].generation=gen; ++n; }
    }
    if(!stable(version,registration_version)) return RTOSTWIN_STATUS_BUSY;
    *count=n; return RTOSTWIN_STATUS_OK;
}
static rtostwin_status_t sample(void *context,rtostwin_health_sample_t *out,rtostwin_health_task_runtime_t *tasks,uint16_t capacity,uint16_t *count)
{
#if defined(configGENERATE_RUN_TIME_STATS) && configGENERATE_RUN_TIME_STATS == 1
    uint32_t saved,version,registration_version,idle_id=0u,idle_generation=0u; unsigned i; uint16_t n=0u;
    uint64_t idle=0u,total; rtostwin_freertos_health_config_t config;
    (void)context;
    if(!out || !tasks || !count || rtostwin_objects_version(&version)!=RTOSTWIN_STATUS_OK) return RTOSTWIN_STATUS_BUSY;
    saved=rtostwin_port_lock(); config=s_config; registration_version=s_version; rtostwin_port_unlock(saved);
    if(!stable(version,registration_version)) return RTOSTWIN_STATUS_BUSY;
    for(i=0u;i<RTOSTWIN_OBJECT_CAPACITY;i++) {
        registration_t r; uint32_t id=0u,gen=0u; uint64_t runtime=0u; bool live;
        saved=rtostwin_port_lock(); r=s_reg[i]; live=r.token && rtostwin_objects_lookup(r.token,1u,&id,&gen)==RTOSTWIN_STATUS_OK;
        if(live) runtime=(uint64_t)ulTaskGetRunTimeCounter(r.handle);
        rtostwin_port_unlock(saved);
        if(live) {
            if(n==capacity) return RTOSTWIN_STATUS_FULL;
            tasks[n].id=id; tasks[n].generation=gen; tasks[n].flags=RTOSTWIN_HEALTH_TASK_RUNTIME_VALID; tasks[n].runtime=runtime; ++n;
            if(r.token==config.idle_token) { idle_id=id; idle_generation=gen; idle=runtime; }
        }
    }
    if(!idle_id || !stable(version,registration_version)) return RTOSTWIN_STATUS_BUSY;
    total=config.read_total(config.context);
    if(!stable(version,registration_version)) return RTOSTWIN_STATUS_BUSY;
    memset(out,0,sizeof(*out)); out->flags=RTOSTWIN_HEALTH_COUNTER_VALID;
    out->counter_epoch=config.counter_epoch; out->counter_hz=config.counter_hz; out->counter_width=config.counter_width;
    out->max_skew_ticks=config.max_skew_ticks; out->idle_id=idle_id; out->idle_generation=idle_generation; out->total=total; out->idle=idle;
    *count=n; return RTOSTWIN_STATUS_OK;
#else
    (void)context; (void)tasks; (void)capacity;
    if(!out || !count) return RTOSTWIN_STATUS_INVALID;
    if(!s_initialized || s_session!=rtostwin_protocol_generation()) return RTOSTWIN_STATUS_NOT_READY;
    memset(out,0,sizeof(*out)); *count=0u; return RTOSTWIN_STATUS_OK;
#endif
}
static rtostwin_status_t watermark(void *context,uint32_t id,uint32_t generation,uint32_t *words)
{
    uint32_t saved,version,rv,health_context; unsigned i; registration_t r={0}; bool found=false,done; uint32_t read;
    (void)context;
    if(!words || rtostwin_objects_version(&version)!=RTOSTWIN_STATUS_OK) return RTOSTWIN_STATUS_BUSY;
    health_context=rtostwin_health_context_generation();
    if(!health_context) { s_scan.active=false; *words=0u; return RTOSTWIN_STATUS_BUSY; }
    saved=rtostwin_port_lock(); rv=s_version;
    for(i=0u;i<RTOSTWIN_OBJECT_CAPACITY;i++) {
        uint32_t current_id,current_generation;
        if(s_reg[i].id==id && s_reg[i].generation==generation && rtostwin_objects_lookup(s_reg[i].token,1u,&current_id,&current_generation)==RTOSTWIN_STATUS_OK && current_id==id && current_generation==generation) { r=s_reg[i]; found=true; break; }
    }
    rtostwin_port_unlock(saved);
    if(!found || !r.stack) return RTOSTWIN_STATUS_UNSUPPORTED;
    if(!stable(version,rv)) { s_scan.active=false; *words=0u; return RTOSTWIN_STATUS_BUSY; }
    if(!s_scan.active || s_scan_id!=id || s_scan_generation!=generation || s_scan_context!=health_context) {
        if(!rtostwin_health_stack_begin(&s_scan,r.stack,r.words,r.pattern,generation)) return RTOSTWIN_STATUS_INVALID;
        s_scan_id=id; s_scan_generation=generation; s_scan_context=health_context;
    }
    done=rtostwin_health_stack_step(&s_scan,generation,64u,words,&read);
    if(!stable(version,rv) || rtostwin_health_context_generation()!=health_context) {
        s_scan.active=false; *words=0u; return RTOSTWIN_STATUS_BUSY;
    }
    return done ? RTOSTWIN_STATUS_OK : RTOSTWIN_STATUS_BUSY;
}
const rtostwin_health_source_t *rtostwin_freertos_health_source(void)
{
    static const rtostwin_health_source_t source={1u,(uint16_t)sizeof(rtostwin_health_source_t),NULL,sample,enumerate,watermark};
    uint32_t saved=rtostwin_port_lock();
    bool ready=s_initialized && s_session==rtostwin_protocol_generation();
    rtostwin_port_unlock(saved); return ready ? &source : NULL;
}
#endif

#include <rtostwin_freertos_trace.h>
#include <rtostwin/config.h>
#include "objects.h"
#include "core/internal.h"

#if (RTOSTWIN_COMPILED_CATEGORIES & 26u) != 0u
static uint32_t s_failures;
void rtostwin_trace_reset(void) { s_failures=0u; }
uint32_t rtostwin_trace_create(uint8_t kind)
{
    uint32_t token,id,generation, saved;
    uint32_t category=kind==1u ? RTOSTWIN_CATEGORY_SCHEDULER : RTOSTWIN_CATEGORY_SYNCHRONIZATION;
    if(kind==0u) return 0u;
#if (RTOSTWIN_COMPILED_CATEGORIES & 2u) == 0u
    if(kind==1u) category=RTOSTWIN_CATEGORY_SYNCHRONIZATION;
#endif
#if (RTOSTWIN_COMPILED_CATEGORIES & 8u) == 0u
    if(kind!=1u) return 0u;
#endif
    saved=rtostwin_port_lock();
    if(rtostwin_objects_create(kind,&token,&id,&generation)!=RTOSTWIN_STATUS_OK) {
        if(s_failures!=UINT32_MAX) ++s_failures;
        (void)rtostwin_record_builtin(0x4002u,kind,s_failures,0u,category);
        rtostwin_record_unavailable(category);
        rtostwin_port_unlock(saved); return 0u;
    }
    if(kind==1u) (void)rtostwin_record_builtin(0x1001u,id,generation,0u,category);
    rtostwin_port_unlock(saved); return token;
}
uint32_t rtostwin_trace_rebind(uint8_t kind)
{
    uint32_t saved=rtostwin_port_lock(), token=0u;
    if(!rtostwin_core_running() && rtostwin_core_initialized() && kind>=1u && kind<=3u) {
        token=rtostwin_trace_create(kind);
        if(kind==3u && token!=0u) (void)rtostwin_objects_consume_initial_give(token);
    }
    rtostwin_port_unlock(saved); return token;
}
void rtostwin_trace_task(uint32_t token, uint16_t event, uint16_t flags)
{
#if (RTOSTWIN_COMPILED_CATEGORIES & 2u) != 0u
    uint32_t id,generation, saved=rtostwin_port_lock();
    if(rtostwin_objects_lookup(token,1u,&id,&generation)!=RTOSTWIN_STATUS_OK) {
        rtostwin_record_unavailable(RTOSTWIN_CATEGORY_SCHEDULER); rtostwin_port_unlock(saved); return;
    }
    (void)rtostwin_record_builtin(event,id,generation,flags,RTOSTWIN_CATEGORY_SCHEDULER);
    rtostwin_port_unlock(saved);
#else
    (void)token; (void)event; (void)flags;
#endif
}
void rtostwin_trace_delete(uint32_t token, uint8_t kind)
{
    uint32_t category=kind==1u ? RTOSTWIN_CATEGORY_SCHEDULER : RTOSTWIN_CATEGORY_SYNCHRONIZATION;
    uint32_t saved;
    if(kind==0u) return;
#if (RTOSTWIN_COMPILED_CATEGORIES & 8u) == 0u
    if(kind!=1u) return;
#endif
    saved=rtostwin_port_lock();
    if(kind==1u) rtostwin_trace_task(token,0x1002u,0u);
    if(rtostwin_objects_remove(token,kind)!=RTOSTWIN_STATUS_OK) rtostwin_record_unavailable(category);
    rtostwin_port_unlock(saved);
}
void rtostwin_trace_resource(uint32_t resource, uint32_t task, uint16_t event, uint8_t kind)
{
#if (RTOSTWIN_COMPILED_CATEGORIES & 8u) != 0u
    uint32_t rid,rgen,tid,tgen, saved=rtostwin_port_lock();
    if(kind==3u && event==0x3002u && rtostwin_objects_consume_initial_give(resource)) {
        rtostwin_port_unlock(saved); return;
    }
    if(rtostwin_objects_lookup(resource,kind,&rid,&rgen)!=RTOSTWIN_STATUS_OK ||
       rtostwin_objects_lookup(task,1u,&tid,&tgen)!=RTOSTWIN_STATUS_OK) {
        rtostwin_record_unavailable(RTOSTWIN_CATEGORY_SYNCHRONIZATION); rtostwin_port_unlock(saved); return;
    }
    (void)rtostwin_record_builtin(event,rid,tid,0u,RTOSTWIN_CATEGORY_SYNCHRONIZATION);
    rtostwin_port_unlock(saved);
#else
    (void)resource; (void)task; (void)event; (void)kind;
#endif
}
#else
uint32_t rtostwin_trace_create(uint8_t kind) { (void)kind; return 0u; }
uint32_t rtostwin_trace_rebind(uint8_t kind) { (void)kind; return 0u; }
void rtostwin_trace_delete(uint32_t token, uint8_t kind) { (void)token; (void)kind; }
void rtostwin_trace_task(uint32_t token, uint16_t event, uint16_t flags) { (void)token; (void)event; (void)flags; }
void rtostwin_trace_resource(uint32_t resource, uint32_t task, uint16_t event, uint8_t kind)
{ (void)resource; (void)task; (void)event; (void)kind; }
#endif

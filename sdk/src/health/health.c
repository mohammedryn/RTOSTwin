#include "health.h"
#include "runtime.h"
#include "core/internal.h"
#include <rtostwin/health.h>
#include <string.h>

typedef struct { uint64_t last; bool attempted, retry; } schedule_t;
typedef struct {
    rtostwin_health_identity_t identity;
    uint64_t previous_runtime;
    uint32_t runtime_delta, watermark, watermark_stamp;
    bool runtime_valid, watermark_valid;
} task_t;
static rtostwin_health_config_t s_config;
static rtostwin_health_source_t s_source;
static task_t s_tasks[RTOSTWIN_OBJECT_CAPACITY];
static rtostwin_health_identity_t s_ids[RTOSTWIN_OBJECT_CAPACITY];
static rtostwin_health_task_runtime_t s_values[RTOSTWIN_OBJECT_CAPACITY];
static uint16_t s_count, s_water_index;
static schedule_t s_schedule[3];
static uint8_t s_next;
static uint32_t s_clock_epoch, s_clock_hz;
static uint64_t s_last_time;
static bool s_time_valid, s_configured, s_baseline;
static rtostwin_health_counter_sample_t s_previous;
static uint32_t s_elapsed,s_idle, s_skew, s_transaction, s_body_epoch, s_cache_stamp;
static uint8_t s_body[24u+RTOSTWIN_OBJECT_CAPACITY*16u];
static uint16_t s_body_length;
static bool s_pending;
static void put16(uint8_t *p,uint16_t v) { p[0]=(uint8_t)v; p[1]=(uint8_t)(v>>8u); }
static void put32(uint8_t *p,uint32_t v) { unsigned i; for(i=0u;i<4u;i++) p[i]=(uint8_t)(v>>(8u*i)); }
bool rtostwin_health_available(void) { return s_configured && ((s_config.sample_period_ms && s_source.sample) || (s_config.watermark_period_ms && s_source.watermark_step)); }
void rtostwin_health_invalidate(void) {
    s_baseline=false; s_pending=false; s_elapsed=s_idle=0u;
    if(s_cache_stamp && s_cache_stamp<UINT32_MAX) ++s_cache_stamp; else s_cache_stamp=0u;
}
uint32_t rtostwin_health_context_generation(void) {
    uint32_t saved=rtostwin_port_lock(), generation=s_cache_stamp;
    rtostwin_port_unlock(saved); return generation;
}
void rtostwin_health_consumed(void) { s_pending=false; }
bool rtostwin_health_pending(uint32_t epoch, const uint8_t **body, uint16_t *length, uint32_t *transaction)
{
    if(s_pending && epoch!=s_body_epoch) rtostwin_health_invalidate();
    if(!s_pending || !body || !length || !transaction) return false;
    *body=s_body; *length=s_body_length; *transaction=s_transaction; return true;
}

void rtostwin_health_reset(void)
{
    memset(&s_config,0,sizeof(s_config)); memset(&s_source,0,sizeof(s_source));
    memset(s_tasks,0,sizeof(s_tasks)); memset(s_schedule,0,sizeof(s_schedule));
    s_count=s_water_index=0u; s_next=0u; s_clock_epoch=s_clock_hz=0u;
    s_last_time=0u; s_time_valid=s_configured=s_baseline=s_pending=false; s_elapsed=s_idle=s_transaction=s_skew=s_body_epoch=0u; s_body_length=0u; s_cache_stamp=1u;
}
rtostwin_status_t rtostwin_health_configure(const rtostwin_health_config_t *config)
{
    uint32_t lock;
    rtostwin_status_t result=RTOSTWIN_STATUS_OK;
    if(config==NULL || config->abi_version!=RTOSTWIN_HEALTH_ABI_VERSION || config->struct_size!=sizeof(*config))
        return RTOSTWIN_STATUS_CONFIG_MISMATCH;
    if(config->source==NULL || config->source->abi_version!=RTOSTWIN_HEALTH_ABI_VERSION || config->source->struct_size!=sizeof(*config->source))
        return RTOSTWIN_STATUS_CONFIG_MISMATCH;
    if((config->sample_period_ms && !config->source->sample) ||
       (config->enumeration_period_ms && !config->source->enumerate) ||
       (config->watermark_period_ms && (!config->source->watermark_step || !config->enumeration_period_ms)))
        return RTOSTWIN_STATUS_INVALID;
    result=rtostwin_core_service_enter();
    if(result!=RTOSTWIN_STATUS_OK) return result;
    lock=rtostwin_port_lock();
    if(!rtostwin_core_initialized()) result=RTOSTWIN_STATUS_NOT_READY;
    else if(rtostwin_core_running()) result=RTOSTWIN_STATUS_BUSY;
    else if(!(rtostwin_core_categories() & RTOSTWIN_CATEGORY_HEALTH)) result=RTOSTWIN_STATUS_UNSUPPORTED;
    else {
        s_config=*config; s_source=*config->source; s_configured=true;
        rtostwin_health_invalidate(); memset(s_schedule,0,sizeof(s_schedule)); memset(s_tasks,0,sizeof(s_tasks));
        s_count=s_water_index=0u; s_time_valid=false; s_next=0u;
    }
    rtostwin_port_unlock(lock); rtostwin_core_service_leave(); return result;
}
static bool due(unsigned phase, uint32_t period, uint32_t hz, uint64_t now)
{
    uint64_t ticks;
    if(!period) return false;
    ticks=s_schedule[phase].retry ? 1u : ((uint64_t)period*hz+999u)/1000u;
    return !s_schedule[phase].attempted || now-s_schedule[phase].last>=ticks;
}
static bool identities_valid(uint16_t count)
{
    uint16_t i,j;
    if(count>RTOSTWIN_OBJECT_CAPACITY) return false;
    for(i=0u;i<count;i++) {
        if(!s_ids[i].id || !s_ids[i].generation) return false;
        for(j=0u;j<i;j++) if(s_ids[i].id==s_ids[j].id) return false;
    }
    return true;
}
static void make_body(const rtostwin_health_sample_t *sample, bool cpu, bool task_valid, uint32_t epoch)
{
    uint16_t i; uint32_t validity=sample ? (sample->flags & RTOSTWIN_HEALTH_HEAP_VALID) : 0u;
    bool stack_valid=s_count!=0u;
    if(s_pending || s_transaction==UINT32_MAX) return;
    for(i=0u;i<s_count;i++) if(!s_cache_stamp || !s_tasks[i].watermark_valid || s_tasks[i].watermark_stamp!=s_cache_stamp) stack_valid=false;
    if(cpu) validity|=2u;
    if(stack_valid) validity|=4u;
    if(task_valid && s_count) validity|=8u;
    if(!validity) return;
    memset(s_body,0,sizeof(s_body)); put32(s_body,validity);
    if(validity&1u) { put32(s_body+4u,sample->heap_free); put32(s_body+8u,sample->heap_min); }
    if(validity&2u) { put32(s_body+12u,s_elapsed); put32(s_body+16u,s_idle); }
    put16(s_body+20u,s_count);
    for(i=0u;i<s_count;i++) { uint8_t *entry=s_body+24u+(size_t)i*16u;
        put32(entry,s_tasks[i].identity.id); put32(entry+4u,s_tasks[i].identity.generation);
        if(validity&4u) put32(entry+8u,s_tasks[i].watermark);
        if(validity&8u) put32(entry+12u,s_tasks[i].runtime_delta);
    }
    s_body_length=(uint16_t)(24u+s_count*16u); s_body_epoch=epoch; ++s_transaction; s_pending=true;
}
void rtostwin_health_service(const rtostwin_clock_info_t *clock, uint64_t now)
{
    uint32_t periods[3];
    unsigned step,phase;
    if(!s_configured || !rtostwin_core_running()) return;
    if(clock==NULL || !clock->epoch || !clock->frequency_hz || now==RTOSTWIN_TIME_UNKNOWN) {
        s_time_valid=false; rtostwin_health_invalidate(); return;
    }
    if(!s_time_valid || s_clock_epoch!=clock->epoch || s_clock_hz!=clock->frequency_hz || now<s_last_time) {
        memset(s_schedule,0,sizeof(s_schedule)); rtostwin_health_invalidate();
        s_clock_epoch=clock->epoch; s_clock_hz=clock->frequency_hz; s_time_valid=true;
    }
    s_last_time=now;
    periods[0]=s_config.enumeration_period_ms; periods[1]=s_config.sample_period_ms; periods[2]=s_config.watermark_period_ms;
    for(step=0u;step<3u;step++) {
        phase=(s_next+step)%3u;
        if(phase==2u && !s_count) continue;
        if(!due(phase,periods[phase],clock->frequency_hz,now)) continue;
        s_schedule[phase].last=now; s_schedule[phase].attempted=true; s_schedule[phase].retry=false; s_next=(uint8_t)((phase+1u)%3u);
        if(phase==0u) {
            uint16_t count=0u,i;
            rtostwin_status_t status=s_source.enumerate(s_source.context,s_ids,RTOSTWIN_OBJECT_CAPACITY,&count);
            if(status==RTOSTWIN_STATUS_OK && identities_valid(count)) {
                bool same=count==s_count;
                for(i=0u;i<count && same;i++) if(s_tasks[i].identity.id!=s_ids[i].id || s_tasks[i].identity.generation!=s_ids[i].generation) same=false;
                if(!same) { memset(s_tasks,0,sizeof(s_tasks)); s_count=count; rtostwin_health_invalidate(); s_water_index=0u;
                    for(i=0u;i<count;i++) s_tasks[i].identity=s_ids[i]; }
            } else {
                uint16_t i;
                rtostwin_health_invalidate();
                for(i=0u;i<s_count;i++) { s_tasks[i].runtime_valid=false; s_tasks[i].watermark_valid=false; }
            }
        } else if(phase==1u) {
            rtostwin_health_sample_t sample; uint16_t count=0u,i; bool valid=true, cpu=false, task_valid=true;
            rtostwin_health_counter_sample_t current; uint64_t task_total=0u;
            memset(&sample,0,sizeof(sample));
            if(s_source.sample(s_source.context,&sample,s_values,RTOSTWIN_OBJECT_CAPACITY,&count)!=RTOSTWIN_STATUS_OK || !rtostwin_core_running()) {
                rtostwin_health_invalidate(); return;
            }
            if((sample.flags & ~3u) || count>RTOSTWIN_OBJECT_CAPACITY || (count && count!=s_count) ||
               (!(sample.flags & RTOSTWIN_HEALTH_HEAP_VALID) && (sample.heap_free || sample.heap_min)) ||
               ((sample.flags & RTOSTWIN_HEALTH_HEAP_VALID) && sample.heap_min>sample.heap_free)) valid=false;
            if(sample.flags & RTOSTWIN_HEALTH_COUNTER_VALID) {
                bool found=false;
                for(i=0u;i<s_count;i++) if(s_tasks[i].identity.id==sample.idle_id && s_tasks[i].identity.generation==sample.idle_generation) found=true;
                if(!found || !sample.counter_epoch || !sample.counter_hz || (sample.counter_width!=32u && sample.counter_width!=64u) ||
                   (sample.counter_width==32u && (sample.total>UINT32_MAX || sample.idle>UINT32_MAX))) valid=false;
            } else if(sample.counter_epoch || sample.counter_hz || sample.counter_width || sample.max_skew_ticks || sample.idle_id ||
                      sample.idle_generation || sample.total || sample.idle) valid=false;
            for(i=0u;i<count && valid;i++) {
                if(s_values[i].id!=s_tasks[i].identity.id || s_values[i].generation!=s_tasks[i].identity.generation ||
                   (s_values[i].flags & ~RTOSTWIN_HEALTH_TASK_RUNTIME_VALID) ||
                   (!(s_values[i].flags & RTOSTWIN_HEALTH_TASK_RUNTIME_VALID) && s_values[i].runtime) ||
                   ((sample.flags & RTOSTWIN_HEALTH_COUNTER_VALID) && sample.counter_width==32u && s_values[i].runtime>UINT32_MAX) ||
                   ((sample.flags & RTOSTWIN_HEALTH_COUNTER_VALID) && (s_values[i].flags & RTOSTWIN_HEALTH_TASK_RUNTIME_VALID) &&
                    s_values[i].id==sample.idle_id && s_values[i].runtime!=sample.idle)) valid=false;
            }
            if(!valid) { rtostwin_health_invalidate(); return; }
            memset(&current,0,sizeof(current));
            current.timestamp=now; current.clock_epoch=clock->epoch; current.clock_hz=clock->frequency_hz;
            current.counter_epoch=sample.counter_epoch; current.counter_hz=sample.counter_hz;
            current.width=sample.counter_width; current.idle_id=sample.idle_id;
            current.idle_generation=sample.idle_generation; current.total=sample.total; current.idle=sample.idle;
            if(s_baseline && (!(sample.flags & RTOSTWIN_HEALTH_COUNTER_VALID) ||
               s_previous.counter_epoch!=current.counter_epoch || s_previous.counter_hz!=current.counter_hz ||
               s_previous.width!=current.width || s_previous.idle_id!=current.idle_id ||
               s_previous.idle_generation!=current.idle_generation)) rtostwin_health_invalidate();
            s_elapsed=s_idle=0u;
            if((sample.flags & RTOSTWIN_HEALTH_COUNTER_VALID) && s_baseline)
                cpu=rtostwin_health_interval(&s_previous,&current,sample.max_skew_ticks>s_skew ? sample.max_skew_ticks : s_skew,&s_elapsed,&s_idle);
            for(i=0u;i<s_count;i++) {
                uint32_t delta=0u;
                bool tv=cpu && count==s_count && (s_values[i].flags & RTOSTWIN_HEALTH_TASK_RUNTIME_VALID) && s_tasks[i].runtime_valid &&
                    rtostwin_health_delta(sample.counter_width,s_tasks[i].previous_runtime,s_values[i].runtime,s_elapsed,&delta);
                s_tasks[i].runtime_delta=tv ? delta : 0u;
                if(!tv) task_valid=false; else task_total+=delta;
            }
            if(task_total>s_elapsed) task_valid=false;
            for(i=0u;i<s_count;i++) {
                s_tasks[i].runtime_valid=count==s_count && (s_values[i].flags & RTOSTWIN_HEALTH_TASK_RUNTIME_VALID)!=0u;
                s_tasks[i].previous_runtime=s_tasks[i].runtime_valid ? s_values[i].runtime : 0u;
            }
            s_previous=current; s_skew=sample.max_skew_ticks;
            s_baseline=(sample.flags & RTOSTWIN_HEALTH_COUNTER_VALID)!=0u;
            make_body(&sample,cpu,task_valid,clock->epoch);
        } else {
            uint32_t value=0u; task_t *task=&s_tasks[s_water_index];
            rtostwin_status_t status=s_source.watermark_step(s_source.context,task->identity.id,task->identity.generation,&value);
            if(status==RTOSTWIN_STATUS_OK && rtostwin_core_running()) {
                task->watermark=value; task->watermark_valid=true; task->watermark_stamp=s_cache_stamp; s_water_index=(uint16_t)((s_water_index+1u)%s_count);
                make_body(NULL,false,false,clock->epoch);
            }
            else if(status==RTOSTWIN_STATUS_BUSY) { s_schedule[phase].retry=true; }
        }
        return;
    }
}

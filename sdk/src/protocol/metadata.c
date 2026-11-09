#include "metadata.h"
#include "v2.h"
#include "core/internal.h"
#include "core/transfer.h"
#include <string.h>

#define RECORD_SCHEMA ((RTOSTWIN_COMPILED_CATEGORIES & RTOSTWIN_CATEGORY_SCHEDULER) ? 2u : 1u)

typedef enum { IDLE, SESSION, BUILD, MAP } replay_stage_t;
static replay_stage_t s_stage;
static uint32_t s_generation, s_session, s_sequence, s_timer_epoch;
static uint64_t s_last_replay;
static bool s_initial, s_timer_valid, s_announced_valid, s_identity_frozen;
static bool s_loss_reported, s_reannounce;
static uint16_t s_build_flags, s_chunk;
static rtostwin_clock_info_t s_cycle, s_announced;
static rtostwin_v2_build_t s_build;
static rtostwin_v2_loss_t s_loss_previous;

void rtostwin_protocol_reset(void)
{
    const uint32_t endian=1u;
    s_generation++; if(s_generation==0u) s_generation++;
    s_session=s_generation; s_sequence=0u; s_timer_epoch=0u; s_last_replay=0u;
    s_stage=IDLE; s_initial=true; s_timer_valid=s_announced_valid=s_identity_frozen=false;
    s_loss_reported=s_reannounce=false;
    s_build_flags=s_chunk=0u;
    memset(&s_build,0,sizeof(s_build)); memset(&s_loss_previous,0,sizeof(s_loss_previous));
    s_build.fingerprint=RTOSTWIN_CONFIG_FINGERPRINT; s_build.word_bytes=4u;
    s_build.endian=(*(const uint8_t *)&endian==1u) ? 1u : 2u;
}

static rtostwin_status_t identity_status(void)
{
    if(!rtostwin_core_initialized()) return RTOSTWIN_STATUS_NOT_READY;
    if(rtostwin_core_running() || s_identity_frozen || rtostwin_transfer_owned()) return RTOSTWIN_STATUS_BUSY;
    return RTOSTWIN_STATUS_OK;
}

static bool id_has_value(const uint8_t *id, size_t length)
{
    size_t i;
    for(i=0u;i<length;i++) if(id[i]!=0u) return true;
    return false;
}

rtostwin_status_t rtostwin_set_session_id(uint32_t session_id)
{
    uint32_t saved=rtostwin_port_lock();
    rtostwin_status_t result=identity_status();
    if(result==RTOSTWIN_STATUS_OK) s_session=session_id;
    rtostwin_port_unlock(saved); return result;
}

rtostwin_status_t rtostwin_set_build_identity(const uint8_t firmware_id[20], const uint8_t sdk_id[32])
{
    uint32_t saved=rtostwin_port_lock();
    rtostwin_status_t result=identity_status();
    if(result==RTOSTWIN_STATUS_OK && ((firmware_id!=NULL && !id_has_value(firmware_id,20u)) ||
                                    (sdk_id!=NULL && !id_has_value(sdk_id,32u)))) result=RTOSTWIN_STATUS_INVALID;
    if(result==RTOSTWIN_STATUS_OK) {
        s_build_flags=0u;
        if(firmware_id!=NULL) { memcpy(s_build.firmware_id,firmware_id,20u); s_build_flags|=0x100u; }
        else memset(s_build.firmware_id,0,20u);
        if(sdk_id!=NULL) { memcpy(s_build.sdk_id,sdk_id,32u); s_build_flags|=0x200u; }
        else memset(s_build.sdk_id,0,32u);
    }
    rtostwin_port_unlock(saved); return result;
}

static bool loss_snapshot(rtostwin_v2_loss_t *loss)
{
    uint32_t saved=rtostwin_port_lock();
    loss->dropped=rtostwin_stats.recorder_dropped;
    loss->overwritten=rtostwin_stats.history_overwritten;
    loss->failed_frames=rtostwin_stats.transport_failed_frames;
    loss->failed_records=rtostwin_stats.transport_failed_records;
    loss->flags=rtostwin_recorder_last_sequence(&loss->last_sequence) ? 1u : 0u;
    if(loss->flags==0u) loss->last_sequence=0u;
    rtostwin_port_unlock(saved);
    return loss->dropped!=s_loss_previous.dropped || loss->overwritten!=s_loss_previous.overwritten ||
           loss->failed_frames!=s_loss_previous.failed_frames || loss->failed_records!=s_loss_previous.failed_records;
}

static uint16_t session_payload(uint8_t *out, size_t capacity, const rtostwin_clock_info_t *clock)
{
    rtostwin_v2_session_t value;
    value.capabilities=(uint16_t)(0x11u|s_build_flags|(clock->frequency_hz!=0u ? 0x400u : 0u));
    value.epoch=clock->epoch; value.frequency_hz=clock->frequency_hz;
    value.resolution_ticks=clock->frequency_hz!=0u ? 1u : 0u;
    value.categories=rtostwin_core_categories(); value.record_capacity=RTOSTWIN_RECORD_CAPACITY;
    value.frame_capacity=RTOSTWIN_FRAME_BYTES; value.clock_reason=clock->reason;
    return rtostwin_v2_session(out,capacity,&value);
}

rtostwin_status_t rtostwin_protocol_prepare(uint16_t max_records, uint16_t *records, uint16_t *bytes)
{
    rtostwin_clock_info_t current, context;
    rtostwin_event_t event;
    rtostwin_v2_loss_t loss;
    uint32_t saved, epoch=0u, next_epoch;
    uint64_t now, timestamp=0u;
    uint8_t *out, type;
    size_t capacity;
    uint16_t count=0u, payload=0u, length, chunk_count=0u;
    bool have_event, have_loss, cycle_session=false;
    rtostwin_status_t result;
    if(records==NULL || bytes==NULL) return RTOSTWIN_STATUS_INVALID;
    *records=*bytes=0u;
    if(max_records==0u) return RTOSTWIN_STATUS_OK;
    saved=rtostwin_port_lock();
    if(!rtostwin_core_running()) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_NOT_READY; }
    (void)rtostwin_get_clock_info(&current);
    now=rtostwin_port_time_now();
    rtostwin_port_unlock(saved);
    have_event=rtostwin_ring_peek_epoch(0u,&event,&epoch)==RTOSTWIN_STATUS_OK;
    if(have_event) rtostwin_clock_context(epoch,&context); else context=current;
    /* An announced context remains usable even after the small clock cache
     * evicts it; its frequency does not change inside an epoch. */
    if(s_announced_valid && context.epoch==s_announced.epoch && context.frequency_hz==0u)
        context=s_announced;
    if(s_stage==IDLE && (s_initial || current.epoch!=s_timer_epoch ||
       (now!=RTOSTWIN_TIME_UNKNOWN && current.frequency_hz!=0u &&
        (!s_timer_valid || now<s_last_replay || now-s_last_replay>=current.frequency_hz)))) {
        s_stage=SESSION; s_cycle=context; s_chunk=0u;
        s_loss_reported=false;
        s_timer_epoch=current.epoch; s_last_replay=now;
        s_timer_valid=now!=RTOSTWIN_TIME_UNKNOWN && current.frequency_hz!=0u;
    }
    if(rtostwin_transfer_take_failure()) s_reannounce=true;
    have_loss=loss_snapshot(&loss);
    if(s_stage==SESSION) { type=RTOSTWIN_V2_SESSION; context=s_cycle; cycle_session=true; }
    else if(s_stage==BUILD || s_stage==MAP) type=RTOSTWIN_V2_METADATA;
    else if(s_reannounce || (have_event && (!s_announced_valid || context.epoch!=s_announced.epoch ||
                          context.frequency_hz!=s_announced.frequency_hz))) type=RTOSTWIN_V2_SESSION;
    else if(have_loss && !s_loss_reported) type=RTOSTWIN_V2_LOSS;
    else if(have_event) type=RTOSTWIN_V2_EVENTS;
    else return RTOSTWIN_STATUS_NOT_READY;
    result=rtostwin_transfer_begin(&out,&capacity);
    if(result!=RTOSTWIN_STATUS_OK) return result;
    if(type==RTOSTWIN_V2_SESSION) payload=session_payload(out+24u,capacity-26u,&context);
    else if(type==RTOSTWIN_V2_METADATA) {
        uint8_t body[60];
        uint16_t total=s_stage==BUILD ? rtostwin_v2_build_schema(body,sizeof(body),&s_build,RECORD_SCHEMA) : 2u;
        size_t room=capacity-42u, offset=(size_t)s_chunk*room, take;
        if(s_stage==MAP) body[0]=body[1]=0u; /* Bare-metal map; registry joins in A4-3. */
        chunk_count=(uint16_t)(((size_t)total+room-1u)/room);
        take=(size_t)total-offset; if(take>room) take=room;
        payload=rtostwin_v2_chunk(out+24u,capacity-26u,s_stage==BUILD ? 1u : 2u,
                                  1u,s_chunk,chunk_count,total,body+offset,take);
    } else if(type==RTOSTWIN_V2_LOSS) payload=rtostwin_v2_loss(out+24u,capacity-26u,&loss);
    else {
        uint16_t limit=(uint16_t)((capacity-30u)/24u);
        if(limit>max_records) limit=max_records;
        timestamp=event.timestamp;
        do {
            if(rtostwin_v2_event_schema(out+28u+(size_t)count*24u,24u,&event,RECORD_SCHEMA)!=24u) break;
            count++;
        } while(count<limit && rtostwin_ring_peek_epoch(count,&event,&next_epoch)==RTOSTWIN_STATUS_OK && next_epoch==epoch);
        if(count==0u) { rtostwin_transfer_abort(); return RTOSTWIN_STATUS_INVALID; }
        rtostwin_v2_put16(out+24u,count); rtostwin_v2_put16(out+26u,RECORD_SCHEMA);
        payload=(uint16_t)(4u+count*24u);
    }
    length=payload!=0u ? rtostwin_v2_frame(out,capacity,type,s_session,s_sequence,timestamp,out+24u,payload) : 0u;
    if(length==0u) { rtostwin_transfer_abort(); return RTOSTWIN_STATUS_INVALID; }
    result=rtostwin_transfer_commit(length,count);
    if(result!=RTOSTWIN_STATUS_OK) { rtostwin_transfer_abort(); return result; }
    s_identity_frozen=true; s_sequence++;
    if(type==RTOSTWIN_V2_SESSION) {
        s_announced=context; s_announced_valid=true; s_reannounce=false;
        if(cycle_session) { s_stage=BUILD; s_chunk=0u; }
    } else if(type==RTOSTWIN_V2_METADATA && ++s_chunk==chunk_count) {
        s_chunk=0u;
        if(s_stage==BUILD) s_stage=MAP;
        else { s_stage=IDLE; s_initial=false; }
    } else if(type==RTOSTWIN_V2_LOSS) { s_loss_previous=loss; s_loss_reported=true; }
    if(count!=0u) (void)rtostwin_ring_consume(count);
    *records=count; *bytes=length;
    return RTOSTWIN_STATUS_OK;
}

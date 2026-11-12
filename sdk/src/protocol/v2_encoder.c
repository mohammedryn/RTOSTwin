#include "v2.h"
#include <string.h>

void rtostwin_v2_put16(uint8_t *out, uint16_t value)
{
    out[0]=(uint8_t)value; out[1]=(uint8_t)(value>>8u);
}
void rtostwin_v2_put32(uint8_t *out, uint32_t value)
{
    out[0]=(uint8_t)value; out[1]=(uint8_t)(value>>8u);
    out[2]=(uint8_t)(value>>16u); out[3]=(uint8_t)(value>>24u);
}
void rtostwin_v2_put64(uint8_t *out, uint64_t value)
{
    /* Two fixed halves avoid variable 64-bit shifts on 32-bit Cortex-M. */
    rtostwin_v2_put32(out,(uint32_t)value);
    rtostwin_v2_put32(out+4u,(uint32_t)(value>>32u));
}

static bool event_id_valid(uint16_t id, uint16_t schema)
{
    return (schema==1u || schema==2u) && (id>=0x8000u || (schema==2u && (id==0x1003u || id==0x1004u)) || (id>=0x1000u && id<=0x1002u) ||
        id==0x2000u || id==0x2001u || (id>=0x3000u && id<=0x3002u) ||
        id==0x3010u || id==0x3011u || (id>=0x4000u && id<=0x4002u));
}

uint16_t rtostwin_v2_session(uint8_t *out, size_t capacity, const rtostwin_v2_session_t *v)
{
    bool valid_clock;
    if(out==NULL || v==NULL || capacity<28u || (v->capabilities&~0x071fu)!=0u ||
       (v->capabilities&3u)==0u || (v->categories&~UINT32_C(31))!=0u ||
       v->record_capacity==0u || v->frame_capacity<54u) return 0u;
    valid_clock=(v->capabilities&0x400u)!=0u;
    if(valid_clock ? (v->epoch==0u || v->frequency_hz==0u || v->resolution_ticks==0u) :
                    (v->frequency_hz!=0u || v->resolution_ticks!=0u)) return 0u;
    rtostwin_v2_put16(out,1u); rtostwin_v2_put16(out+2u,v->capabilities);
    rtostwin_v2_put32(out+4u,v->epoch); rtostwin_v2_put32(out+8u,v->frequency_hz);
    rtostwin_v2_put32(out+12u,v->resolution_ticks); rtostwin_v2_put32(out+16u,v->categories);
    rtostwin_v2_put16(out+20u,v->record_capacity); rtostwin_v2_put16(out+22u,v->frame_capacity);
    rtostwin_v2_put32(out+24u,v->clock_reason); return 28u;
}

uint16_t rtostwin_v2_events_schema(uint8_t *out, size_t capacity, const rtostwin_event_t *events, uint16_t count, uint16_t schema)
{
    uint16_t i;
    size_t length;
    if(out==NULL || events==NULL || capacity<4u || count==0u ||
       count>(capacity-4u)/24u || count>(65535u-4u)/24u) return 0u;
    for(i=0u;i<count;i++)
        if(events[i].timestamp==UINT64_MAX || (events[i].flags&~1u)!=0u || !event_id_valid(events[i].id,schema)) return 0u;
    length=4u+(size_t)count*24u;
    rtostwin_v2_put16(out,count); rtostwin_v2_put16(out+2u,schema);
    for(i=0u;i<count;i++) {
        uint8_t *record=out+4u+(size_t)i*24u;
        (void)rtostwin_v2_event_schema(record,24u,&events[i],schema);
    }
    return (uint16_t)length;
}

uint16_t rtostwin_v2_events(uint8_t *out, size_t capacity, const rtostwin_event_t *events, uint16_t count)
{ return rtostwin_v2_events_schema(out,capacity,events,count,1u); }

uint16_t rtostwin_v2_event_schema(uint8_t *out, size_t capacity, const rtostwin_event_t *event, uint16_t schema)
{
    if(out==NULL || event==NULL || capacity<24u || event->timestamp==UINT64_MAX ||
       (event->flags&~1u)!=0u || !event_id_valid(event->id,schema)) return 0u;
    rtostwin_v2_put64(out,event->timestamp); rtostwin_v2_put32(out+8u,event->sequence);
    rtostwin_v2_put16(out+12u,event->id); rtostwin_v2_put16(out+14u,event->flags);
    rtostwin_v2_put32(out+16u,event->arg0); rtostwin_v2_put32(out+20u,event->arg1);
    return 24u;
}

uint16_t rtostwin_v2_event(uint8_t *out, size_t capacity, const rtostwin_event_t *event)
{ return rtostwin_v2_event_schema(out,capacity,event,1u); }

uint16_t rtostwin_v2_build_schema(uint8_t *out, size_t capacity, const rtostwin_v2_build_t *v, uint16_t schema)
{
    if(out==NULL || v==NULL || capacity<60u || (schema!=1u && schema!=2u) || v->word_bytes!=4u || v->endian<1u || v->endian>2u) return 0u;
    memcpy(out,v->firmware_id,20u); memcpy(out+20u,v->sdk_id,32u);
    rtostwin_v2_put32(out+52u,v->fingerprint); out[56]=v->word_bytes; out[57]=v->endian;
    rtostwin_v2_put16(out+58u,schema); return 60u;
}

uint16_t rtostwin_v2_build(uint8_t *out, size_t capacity, const rtostwin_v2_build_t *v)
{ return rtostwin_v2_build_schema(out,capacity,v,1u); }

uint16_t rtostwin_v2_chunk(uint8_t *out, size_t capacity, uint8_t kind,
                         uint32_t transaction, uint16_t index, uint16_t count,
                         uint32_t total_bytes, const uint8_t *data, size_t bytes)
{
    if(out==NULL || data==NULL || capacity<17u || bytes==0u || bytes>capacity-16u ||
       bytes>65535u-16u || kind>2u || transaction==0u || count==0u || index>=count ||
       count>total_bytes || bytes>total_bytes) return 0u;
    memmove(out+16u,data,bytes);
    rtostwin_v2_put16(out,1u); out[2]=kind; out[3]=0u;
    rtostwin_v2_put32(out+4u,transaction); rtostwin_v2_put16(out+8u,index);
    rtostwin_v2_put16(out+10u,count); rtostwin_v2_put32(out+12u,total_bytes);
    return (uint16_t)(16u+bytes);
}

uint16_t rtostwin_v2_loss(uint8_t *out, size_t capacity, const rtostwin_v2_loss_t *v)
{
    if(out==NULL || v==NULL || capacity<24u || (v->flags&~1u)!=0u ||
       (v->flags==0u && v->last_sequence!=0u)) return 0u;
    rtostwin_v2_put16(out,1u); rtostwin_v2_put16(out+2u,v->flags);
    rtostwin_v2_put32(out+4u,v->dropped); rtostwin_v2_put32(out+8u,v->overwritten);
    rtostwin_v2_put32(out+12u,v->failed_frames); rtostwin_v2_put32(out+16u,v->failed_records);
    rtostwin_v2_put32(out+20u,v->last_sequence); return 24u;
}

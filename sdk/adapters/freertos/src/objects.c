#include "objects.h"
#include <rtostwin/port.h>
#include <rtostwin/config.h>
#if (RTOSTWIN_COMPILED_CATEGORIES & 26u) != 0u

#define NONE RTOSTWIN_OBJECT_CAPACITY
#ifndef RTOSTWIN_OBJECT_TOKEN_GENERATION_MAX
#define RTOSTWIN_OBJECT_TOKEN_GENERATION_MAX (UINT32_MAX >> 6u)
#endif
#ifndef RTOSTWIN_OBJECT_ID_MAX
#define RTOSTWIN_OBJECT_ID_MAX UINT32_MAX
#endif
#ifndef RTOSTWIN_OBJECT_TRANSACTION_MAX
#define RTOSTWIN_OBJECT_TRANSACTION_MAX UINT32_MAX
#endif
#if RTOSTWIN_OBJECT_TOKEN_GENERATION_MAX < 1 || RTOSTWIN_OBJECT_TOKEN_GENERATION_MAX > (UINT32_MAX >> 6u)
#error "Invalid token generation limit"
#endif
#define TOKEN_GENERATION_MAX RTOSTWIN_OBJECT_TOKEN_GENERATION_MAX
typedef struct {
    uint32_t token_generation, id, generation;
    uint8_t next, kind;
    bool active, initial_give;
} object_slot_t;
static object_slot_t rtostwin_object_slots[RTOSTWIN_OBJECT_CAPACITY];
static uint8_t s_free;
static uint32_t s_last_id, s_transaction;
static bool s_initialized, s_map_unavailable;

void rtostwin_objects_reset(void)
{
    uint32_t saved = rtostwin_port_lock();
    unsigned i;
    s_free=NONE;
    for (i=RTOSTWIN_OBJECT_CAPACITY; i>0u; --i) {
        object_slot_t *slot=&rtostwin_object_slots[i-1u];
        slot->id=0u; slot->generation=0u; slot->kind=0u; slot->active=false;
        if(slot->token_generation<TOKEN_GENERATION_MAX) {
            slot->next=s_free; s_free=(uint8_t)(i-1u);
        }
    }
    s_last_id=0u; s_transaction=1u; s_initialized=true; s_map_unavailable=false;
    rtostwin_port_unlock(saved);
}

rtostwin_status_t rtostwin_objects_version(uint32_t *out)
{
    uint32_t saved;
    rtostwin_status_t result=RTOSTWIN_STATUS_OK;
    if(out==NULL) return RTOSTWIN_STATUS_INVALID;
    saved=rtostwin_port_lock();
    if(!s_initialized || s_map_unavailable) result=RTOSTWIN_STATUS_NOT_READY;
    else *out=s_transaction;
    rtostwin_port_unlock(saved); return result;
}

rtostwin_status_t rtostwin_objects_create(uint8_t kind, uint32_t *token, uint32_t *id, uint32_t *generation)
{
    uint32_t saved;
    object_slot_t *slot;
    uint8_t index;
    if (kind<1u || kind>5u || token==NULL || id==NULL || generation==NULL) return RTOSTWIN_STATUS_INVALID;
    saved=rtostwin_port_lock();
    if (!s_initialized || s_map_unavailable || s_free==NONE || s_last_id==RTOSTWIN_OBJECT_ID_MAX || s_transaction==RTOSTWIN_OBJECT_TRANSACTION_MAX) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_FULL; }
    index=s_free; slot=&rtostwin_object_slots[index]; s_free=slot->next;
    ++slot->token_generation;
    ++s_transaction; slot->id=++s_last_id; slot->generation=slot->id; slot->kind=kind; slot->active=true; slot->initial_give=(kind==3u);
    *token=(slot->token_generation<<6u) | (uint32_t)(index+1u);
    *id=slot->id; *generation=slot->generation;
    rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_OK;
}

static object_slot_t *resolve(uint32_t token, uint8_t kind)
{
    uint32_t index=token & 63u;
    object_slot_t *slot;
    if (index==0u || index>RTOSTWIN_OBJECT_CAPACITY) return NULL;
    slot=&rtostwin_object_slots[index-1u];
    return slot->active && slot->kind==kind && slot->token_generation==(token>>6u) ? slot : NULL;
}

rtostwin_status_t rtostwin_objects_lookup(uint32_t token, uint8_t kind, uint32_t *id, uint32_t *generation)
{
    uint32_t saved;
    object_slot_t *slot;
    if (id==NULL || generation==NULL) return RTOSTWIN_STATUS_INVALID;
    saved=rtostwin_port_lock(); slot=resolve(token,kind);
    if (slot==NULL) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_INVALID; }
    *id=slot->id; *generation=slot->generation;
    rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_OK;
}

bool rtostwin_objects_consume_initial_give(uint32_t token)
{
    uint32_t saved=rtostwin_port_lock();
    object_slot_t *slot=resolve(token,3u);
    bool result=slot!=NULL && slot->initial_give;
    if(result) slot->initial_give=false;
    rtostwin_port_unlock(saved); return result;
}

rtostwin_status_t rtostwin_objects_remove(uint32_t token, uint8_t kind)
{
    uint32_t saved=rtostwin_port_lock();
    object_slot_t *slot=resolve(token,kind);
    if (slot==NULL) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_INVALID; }
    if(s_transaction==RTOSTWIN_OBJECT_TRANSACTION_MAX) {
        slot->active=false; s_map_unavailable=true;
        rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_FULL;
    }
    ++s_transaction; slot->active=false;
    if (slot->token_generation<TOKEN_GENERATION_MAX) {
        slot->next=s_free; s_free=(uint8_t)(slot-rtostwin_object_slots);
    }
    rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_OK;
}

static void put32(uint8_t *out, uint32_t value)
{
    unsigned i;
    for(i=0u;i<4u;++i) out[i]=(uint8_t)(value>>(8u*i));
}
rtostwin_status_t rtostwin_objects_snapshot(void *context, uint8_t *out, uint16_t capacity, uint16_t *length, uint32_t *transaction)
{
    uint32_t saved, version;
    unsigned i,count=0u;
    (void)context;
    if(out==NULL || length==NULL || transaction==NULL || capacity<2u) return RTOSTWIN_STATUS_INVALID;
    saved=rtostwin_port_lock();
    if(!s_initialized || s_map_unavailable) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_FULL; }
    version=s_transaction;
    rtostwin_port_unlock(saved);
    for(i=0u;i<RTOSTWIN_OBJECT_CAPACITY;++i) {
        object_slot_t slot;
        saved=rtostwin_port_lock(); slot=rtostwin_object_slots[i]; rtostwin_port_unlock(saved);
        if(slot.active) {
            uint8_t *entry;
            if(capacity<2u+(count+1u)*12u) return RTOSTWIN_STATUS_FULL;
            entry=out+2u+count*12u;
            put32(entry,slot.id); put32(entry+4u,slot.generation);
            entry[8]=slot.kind; entry[9]=entry[10]=entry[11]=0u; ++count;
        }
    }
    saved=rtostwin_port_lock();
    if(s_map_unavailable) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_FULL; }
    if(version!=s_transaction) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_BUSY; }
    rtostwin_port_unlock(saved);
    out[0]=(uint8_t)count; out[1]=0u;
    *length=(uint16_t)(2u+count*12u); *transaction=version;
    return RTOSTWIN_STATUS_OK;
}

#endif /* registry categories */

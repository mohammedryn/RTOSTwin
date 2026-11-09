#include "objects.h"
#include <rtostwin/port.h>

#define NONE 32u
#define TOKEN_GENERATION_MAX (UINT32_MAX >> 6u)
typedef struct {
    uint32_t token_generation, id, generation;
    uint8_t next, kind;
    bool active;
} object_slot_t;
static object_slot_t s_slots[RTOSTWIN_OBJECT_CAPACITY];
static uint8_t s_free;
static uint32_t s_last_id, s_transaction;

void rtostwin_objects_reset(void)
{
    uint32_t saved = rtostwin_port_lock();
    unsigned i;
    for (i=0u; i<RTOSTWIN_OBJECT_CAPACITY; ++i) {
        s_slots[i].token_generation=0u; s_slots[i].id=0u; s_slots[i].generation=0u;
        s_slots[i].kind=0u; s_slots[i].active=false; s_slots[i].next=(uint8_t)(i+1u);
    }
    s_free=0u; s_last_id=0u; s_transaction=1u;
    rtostwin_port_unlock(saved);
}

rtostwin_status_t rtostwin_objects_create(uint8_t kind, uint32_t *token, uint32_t *id, uint32_t *generation)
{
    uint32_t saved;
    object_slot_t *slot;
    uint8_t index;
    if (kind<1u || kind>5u || token==NULL || id==NULL || generation==NULL) return RTOSTWIN_STATUS_INVALID;
    saved=rtostwin_port_lock();
    if (s_free==NONE || s_last_id==UINT32_MAX || s_transaction==UINT32_MAX) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_FULL; }
    index=s_free; slot=&s_slots[index]; s_free=slot->next;
    ++slot->token_generation;
    ++s_transaction; slot->id=++s_last_id; slot->generation=slot->id; slot->kind=kind; slot->active=true;
    *token=(slot->token_generation<<6u) | (uint32_t)(index+1u);
    *id=slot->id; *generation=slot->generation;
    rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_OK;
}

static object_slot_t *resolve(uint32_t token, uint8_t kind)
{
    uint32_t index=token & 63u;
    object_slot_t *slot;
    if (index==0u || index>RTOSTWIN_OBJECT_CAPACITY) return NULL;
    slot=&s_slots[index-1u];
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

rtostwin_status_t rtostwin_objects_remove(uint32_t token, uint8_t kind)
{
    uint32_t saved=rtostwin_port_lock();
    object_slot_t *slot=resolve(token,kind);
    if (slot==NULL) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_INVALID; }
    if(s_transaction==UINT32_MAX) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_FULL; }
    ++s_transaction; slot->active=false;
    if (slot->token_generation<TOKEN_GENERATION_MAX) {
        slot->next=s_free; s_free=(uint8_t)(slot-s_slots);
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
    uint32_t saved;
    unsigned i,count=0u;
    (void)context;
    if(out==NULL || length==NULL || transaction==NULL) return RTOSTWIN_STATUS_INVALID;
    saved=rtostwin_port_lock();
    for(i=0u;i<RTOSTWIN_OBJECT_CAPACITY;++i) if(s_slots[i].active) ++count;
    if(capacity<2u+count*12u) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_FULL; }
    out[0]=(uint8_t)count; out[1]=0u; count=0u;
    for(i=0u;i<RTOSTWIN_OBJECT_CAPACITY;++i) if(s_slots[i].active) {
        uint8_t *entry=out+2u+count*12u;
        put32(entry,s_slots[i].id); put32(entry+4u,s_slots[i].generation);
        entry[8]=s_slots[i].kind; entry[9]=entry[10]=entry[11]=0u; ++count;
    }
    *length=(uint16_t)(2u+count*12u); *transaction=s_transaction;
    rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_OK;
}

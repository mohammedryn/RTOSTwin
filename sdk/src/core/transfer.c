#include "internal.h"
#include "transfer.h"
#include <string.h>

typedef enum { FREE, BUILDING, READY, IN_FLIGHT } slot_state_t;
typedef struct {
    uint16_t length, records;
    slot_state_t state;
} tx_slot_t;

static tx_slot_t s_slots[2];
/* Payload storage is separate from slot ownership metadata for footprint audits. */
static uint8_t rtostwin_frame_storage[2][RTOSTWIN_FRAME_BYTES];
/* Two slots plus the -1 sentinel fit in a byte on every supported target. */
static int8_t s_owned = -1;
static int8_t s_building = -1;
static uint8_t s_next;
static bool s_failed;

void rtostwin_transfer_reset(void)
{
    memset(s_slots, 0, sizeof(s_slots));
    s_owned = -1;
    s_building = -1;
    s_next = 0u;
    s_failed = false;
}

bool rtostwin_transfer_owned(void) { return s_owned >= 0 || s_building >= 0; }
bool rtostwin_transfer_quiescent(void)
{ return s_owned < 0 && s_building < 0 && s_slots[0].state == FREE && s_slots[1].state == FREE
#if RTOSTWIN_PROFILE == RTOSTWIN_PROFILE_FLIGHT
    && !s_failed
#endif
    ; }

bool rtostwin_transfer_take_failure(void)
{
    uint32_t saved=rtostwin_port_lock();
    bool failed=s_failed;
    s_failed=false;
    rtostwin_port_unlock(saved);
    return failed;
}

rtostwin_status_t rtostwin_transfer_queue(const uint8_t *data, size_t length, uint16_t records)
{
    uint8_t *out;
    size_t capacity;
    rtostwin_status_t result;
    if (data == NULL || length == 0u || length > RTOSTWIN_FRAME_BYTES)
        return RTOSTWIN_STATUS_INVALID;
    result=rtostwin_transfer_begin(&out,&capacity);
    if(result!=RTOSTWIN_STATUS_OK) return result;
    (void)capacity;
    memmove(out,data,length);
    return rtostwin_transfer_commit((uint16_t)length,records);
}

rtostwin_status_t rtostwin_transfer_begin(uint8_t **out, size_t *capacity)
{
    uint32_t saved;
    if(out==NULL || capacity==NULL) return RTOSTWIN_STATUS_INVALID;
    saved=rtostwin_port_lock();
    if(s_building>=0) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_BUSY;
    }
    if (s_slots[s_next].state != FREE) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_FULL;
    }
    s_building=(int)s_next;
    s_slots[s_next].state=BUILDING;
    *out=rtostwin_frame_storage[s_next];
    *capacity=RTOSTWIN_FRAME_BYTES;
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}

rtostwin_status_t rtostwin_transfer_commit(uint16_t length, uint16_t records)
{
    uint32_t saved=rtostwin_port_lock();
    if(s_building<0) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    if(length==0u || length>RTOSTWIN_FRAME_BYTES) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_INVALID;
    }
    s_slots[s_building].length=length;
    s_slots[s_building].records=records;
    s_slots[s_building].state=READY;
    s_building=-1;
    s_next ^= 1u;
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}

#if (RTOSTWIN_COMPILED_CATEGORIES & 16u) != 0u
rtostwin_status_t rtostwin_transfer_commit_running(uint16_t length, uint16_t records)
{
    uint32_t saved=rtostwin_port_lock();
    rtostwin_status_t result=rtostwin_core_running() ? rtostwin_transfer_commit(length,records) : RTOSTWIN_STATUS_NOT_READY;
    rtostwin_port_unlock(saved); return result;
}
#endif

void rtostwin_transfer_abort(void)
{
    uint32_t saved=rtostwin_port_lock();
    if(s_building>=0) {
        s_slots[s_building].state=FREE;
        s_building=-1;
    }
    rtostwin_port_unlock(saved);
}

rtostwin_status_t rtostwin_transfer_send(void)
{
    uint16_t ignored;
    bool attempted;
    return rtostwin_transfer_send_bytes(&ignored, &attempted);
}

rtostwin_status_t rtostwin_transfer_send_bytes(uint16_t *accepted_bytes, bool *attempted)
{
    rtostwin_status_t result;
    uint16_t length;
    uint32_t saved;
    if(accepted_bytes==NULL || attempted==NULL) return RTOSTWIN_STATUS_INVALID;
    *accepted_bytes=0u;
    *attempted=false;
    saved = rtostwin_port_lock();
    unsigned index = s_next; /* Oldest slot, unless only one was queued. */
    if (s_owned >= 0) {
        rtostwin_stats_add(&rtostwin_stats.transport_busy, 1u);
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_BUSY;
    }
    if (s_slots[index].state != READY) index ^= 1u;
    if (s_slots[index].state != READY) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    s_slots[index].state = IN_FLIGHT;
    length=s_slots[index].length;
    s_owned = (int)index; /* Publish before backend call: completion can be inline. */
    rtostwin_port_unlock(saved);
    *attempted=true;
    result = rtostwin_port_tx_start(rtostwin_frame_storage[index], length);
    if(result==RTOSTWIN_STATUS_OK) *accepted_bytes=length;
    if (result != RTOSTWIN_STATUS_OK) {
        saved = rtostwin_port_lock();
        s_owned = -1;
        s_slots[index].state = READY; /* No ownership: retain exact retry bytes. */
        if (result == RTOSTWIN_STATUS_BUSY)
            rtostwin_stats_add(&rtostwin_stats.transport_busy, 1u);
        rtostwin_port_unlock(saved);
    }
    return result;
}

void rtostwin_tx_complete(bool success)
{
    uint32_t saved = rtostwin_port_lock();
    if (s_owned >= 0) {
        tx_slot_t *slot = &s_slots[s_owned];
        if (success) rtostwin_stats_add(&rtostwin_stats.records_sent, slot->records);
        else {
            s_failed = true;
            rtostwin_stats_add(&rtostwin_stats.transport_failed_frames, 1u);
            rtostwin_stats_add(&rtostwin_stats.transport_failed_records, slot->records);
        }
        slot->state = FREE;
        s_owned = -1;
    }
    rtostwin_port_unlock(saved);
}

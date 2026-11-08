#include "internal.h"
#include "transfer.h"
#include <string.h>

typedef enum { FREE, READY, IN_FLIGHT } slot_state_t;
typedef struct {
    uint8_t bytes[RTOSTWIN_FRAME_BYTES];
    uint16_t length, records;
    slot_state_t state;
} tx_slot_t;

static tx_slot_t s_slots[2];
static int s_owned = -1;
static unsigned s_next;

void rtostwin_transfer_reset(void)
{
    memset(s_slots, 0, sizeof(s_slots));
    s_owned = -1;
    s_next = 0u;
}

bool rtostwin_transfer_owned(void) { return s_owned >= 0; }

rtostwin_status_t rtostwin_transfer_queue(const uint8_t *data, size_t length, uint16_t records)
{
    uint32_t saved;
    unsigned index;
    if (data == NULL || length == 0u || length > RTOSTWIN_FRAME_BYTES)
        return RTOSTWIN_STATUS_INVALID;
    saved = rtostwin_port_lock();
    index = s_next;
    if (s_slots[index].state != FREE) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_FULL;
    }
    memcpy(s_slots[index].bytes, data, length);
    s_slots[index].length = (uint16_t)length;
    s_slots[index].records = records;
    s_slots[index].state = READY;
    s_next ^= 1u;
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}

rtostwin_status_t rtostwin_transfer_send(void)
{
    rtostwin_status_t result;
    uint32_t saved = rtostwin_port_lock();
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
    s_owned = (int)index; /* Publish before backend call: completion can be inline. */
    rtostwin_port_unlock(saved);
    result = rtostwin_port_tx_start(s_slots[index].bytes, s_slots[index].length);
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
            rtostwin_stats_add(&rtostwin_stats.transport_failed_frames, 1u);
            rtostwin_stats_add(&rtostwin_stats.transport_failed_records, slot->records);
        }
        slot->state = FREE;
        s_owned = -1;
    }
    rtostwin_port_unlock(saved);
}

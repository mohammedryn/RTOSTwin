#include <assert.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/events.h>
#include "ring.h"
#include "core/internal.h"
#include "fakes/fake_port.h"

int main(void)
{
    rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    rtostwin_event_t event;
    rtostwin_stats_t stats;
    fake_port_reset();
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u, 1u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_isr_exit(3u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_isr_enter(3u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_isr_enter(7u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_isr_exit(3u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_isr_exit(7u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_isr_exit(3u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_count() == 4u);
    assert(rtostwin_ring_peek_at(0u, &event) == RTOSTWIN_STATUS_OK);
    assert(event.id == 0x2000u && event.flags == 1u && event.arg0 == 3u && event.arg1 == 1u);
    assert(rtostwin_ring_peek_at(1u, &event) == RTOSTWIN_STATUS_OK);
    assert(event.id == 0x2000u && event.arg0 == 7u && event.arg1 == 2u);
    assert(rtostwin_ring_peek_at(2u, &event) == RTOSTWIN_STATUS_OK);
    assert(event.id == 0x2001u && event.arg0 == 7u && event.arg1 == 2u);
    assert(rtostwin_ring_peek_at(3u, &event) == RTOSTWIN_STATUS_OK);
    assert(event.id == 0x2001u && event.arg0 == 3u && event.arg1 == 1u);
    assert(fake_lock_depth == 0u);
    assert(rtostwin_ring_consume(4u) == RTOSTWIN_STATUS_OK);
    /* A pause invalidates nesting; stopped calls consume no record sequence. */
    assert(rtostwin_isr_enter(40u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_isr_exit(40u) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_isr_enter(41u) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_isr_exit(40u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_isr_exit(41u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_isr_enter(42u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_isr_exit(42u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_peek_at(0u, &event) == RTOSTWIN_STATUS_OK && event.sequence == 4u && event.arg1 == 1u);
    assert(rtostwin_ring_peek_at(1u, &event) == RTOSTWIN_STATUS_OK && event.sequence == 5u && event.arg0 == 42u && event.arg1 == 1u);
    assert(rtostwin_ring_peek_at(2u, &event) == RTOSTWIN_STATUS_OK && event.sequence == 6u && event.arg1 == 1u);
    rtostwin_get_stats(&stats);
    assert(stats.recorder_dropped == 0u);
    assert(rtostwin_ring_consume(3u) == RTOSTWIN_STATUS_OK);
    /* Overflow bookkeeping must also be discarded at the boundary. */
    for (unsigned i = 0; i < 32u; ++i) (void)rtostwin_isr_enter((uint16_t)i);
    assert(rtostwin_isr_enter(55u) == RTOSTWIN_STATUS_FULL);
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK);
    rtostwin_get_stats(&stats);
    { uint32_t dropped = stats.recorder_dropped;
      assert(rtostwin_isr_exit(55u) == RTOSTWIN_STATUS_NOT_READY);
      rtostwin_get_stats(&stats); assert(stats.recorder_dropped == dropped); }
    assert(rtostwin_ring_consume(rtostwin_ring_count()) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_isr_enter(56u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_peek(&event) == RTOSTWIN_STATUS_OK && event.arg1 == 1u);
    assert(rtostwin_isr_exit(56u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_consume(rtostwin_ring_count()) == RTOSTWIN_STATUS_OK);
    for (unsigned i = 0; i < 32u; ++i) (void)rtostwin_isr_enter((uint16_t)i);
    assert(rtostwin_isr_enter(55u) == RTOSTWIN_STATUS_FULL);
    assert(rtostwin_isr_exit(55u) == RTOSTWIN_STATUS_FULL);
    for (unsigned i = 32u; i > 0u; --i) (void)rtostwin_isr_exit((uint16_t)(i - 1u));
    assert(rtostwin_isr_exit(0u) == RTOSTWIN_STATUS_INVALID);
    rtostwin_get_stats(&stats);
    assert(stats.recorder_dropped >= 2u);
    assert(rtostwin_ring_consume(rtostwin_ring_count()) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_isr_enter(9u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_peek(&event) == RTOSTWIN_STATUS_OK);
    assert(event.arg0 == 9u && event.arg1 == 1u);
    assert(rtostwin_isr_exit(9u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_record_builtin(0x1000u,7u,2u,0u,RTOSTWIN_CATEGORY_SCHEDULER)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_peek_at(2u,&event)==RTOSTWIN_STATUS_OK);
    assert(event.id==0x1000u && event.arg0==7u && event.arg1==2u);
    assert(fake_lock_depth == 0u);
    return 0;
}

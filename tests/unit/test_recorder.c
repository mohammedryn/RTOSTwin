#include <assert.h>
#include <rtostwin/rtostwin.h>
#include "ring.h"
#include "fakes/fake_port.h"

static void setup(uint32_t categories)
{
    rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    config.enabled_categories = categories;
    (void)rtostwin_stop();
    fake_port_reset();
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
}

int main(void)
{
    rtostwin_event_t event;
    rtostwin_stats_t stats;
    uint32_t arg0=11u,arg1=22u;
    assert(sizeof(event) == 24u);
    assert(rtostwin_record(0x8001u,1u,2u) == RTOSTWIN_STATUS_NOT_READY);
    setup(1u);
    assert(rtostwin_record(0u,1u,2u) == RTOSTWIN_STATUS_INVALID);
    fake_time_value = UINT64_C(0x100000010);
    RTOSTWIN_EVENT(0x8001u,arg0++,arg1++);
    assert(arg0==12u && arg1==23u);
    assert(rtostwin_ring_peek(&event) == RTOSTWIN_STATUS_OK);
    assert(event.timestamp == fake_time_value && event.sequence == 0u);
    assert(event.id == 0x8001u && event.flags == 0u && event.arg0 == 11u && event.arg1 == 22u);
    assert(rtostwin_record_isr(0x8002u,33u,44u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_peek_at(1u,&event) == RTOSTWIN_STATUS_OK);
    assert(event.sequence == 1u && event.flags == RTOSTWIN_EVENT_FLAG_ISR);
    assert(rtostwin_ring_count() == 2u);
    assert(rtostwin_ring_consume(3u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_ring_count() == 2u);
    assert(rtostwin_ring_consume(2u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_peek(&event) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_ring_peek(NULL) == RTOSTWIN_STATUS_INVALID);
    setup(0u);
    fake_time_reads = 0u;
    assert(rtostwin_record(0x8001u,1u,2u) == RTOSTWIN_STATUS_OK);
    assert(fake_time_reads == 0u && rtostwin_ring_count() == 0u);
    rtostwin_get_stats(&stats);
    assert(stats.records_written == 0u && stats.recorder_dropped == 0u);
    setup(1u);
    fake_time_value = RTOSTWIN_TIME_UNKNOWN;
    assert(rtostwin_record(0x8001u,1u,2u) == RTOSTWIN_STATUS_NOT_READY);
    fake_time_value = 123u;
    assert(rtostwin_record(0x8001u,1u,2u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_peek(&event) == RTOSTWIN_STATUS_OK && event.sequence == 1u);
    rtostwin_get_stats(&stats);
    assert(stats.recorder_dropped == 1u && stats.records_written == 1u);
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8001u,1u,2u) == RTOSTWIN_STATUS_NOT_READY);
    assert(fake_lock_depth == 0u);
    return 0;
}

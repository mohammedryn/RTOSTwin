#include <assert.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/flight.h>
#include <rtostwin/events.h>
#include "core/internal.h"
#include "recording/ring.h"
#include "fakes/fake_port.h"
#if (RTOSTWIN_COMPILED_CATEGORIES & 16u) != 0u
#include <rtostwin/health.h>
static unsigned samples;
static rtostwin_status_t sample(void *context, rtostwin_health_sample_t *snapshot,
    rtostwin_health_task_runtime_t *tasks, uint16_t capacity, uint16_t *count)
{
    (void)context; (void)snapshot; (void)tasks; (void)capacity; (void)count;
    assert(fake_lock_depth == 0u); ++samples;
    return RTOSTWIN_STATUS_BUSY;
}
#endif

int main(void)
{
    rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    rtostwin_flight_info_t info;
    rtostwin_stats_t stats;
    rtostwin_event_t event;
    uint32_t i;
    fake_port_reset();
    assert(rtostwin_trigger(1u, 0u) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_rearm() == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
#if (RTOSTWIN_COMPILED_CATEGORIES & 16u) != 0u
    {
        static rtostwin_health_source_t source = RTOSTWIN_HEALTH_SOURCE_INIT;
        rtostwin_health_config_t health = RTOSTWIN_HEALTH_CONFIG_INIT;
        source.sample = sample;
        health.source = &source;
        health.enumeration_period_ms = 0u;
        health.sample_period_ms = 1u;
        assert(rtostwin_health_configure(&health) == RTOSTWIN_STATUS_OK);
    }
#endif
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_trigger(1u, 0u) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_clock_discontinuity(1000000u, RTOSTWIN_CLOCK_REASON_FREQUENCY) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_trigger(1u, RTOSTWIN_RECORD_CAPACITY) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_get_flight_info(&info) == RTOSTWIN_STATUS_OK && info.retained_records == 0u);
    fake_time_value = RTOSTWIN_TIME_UNKNOWN;
    assert(rtostwin_trigger(1u, 0u) == RTOSTWIN_STATUS_NOT_READY);
    fake_time_value = 100u;
#if (RTOSTWIN_COMPILED_CATEGORIES & 16u) != 0u
    {
        uint32_t reads = fake_time_reads;
        assert(rtostwin_poll(0u).status == RTOSTWIN_STATUS_OK);
        assert(samples == 0u && fake_time_reads == reads);
        assert(rtostwin_poll(4u).bytes_submitted == 0u);
        assert(samples == 1u && fake_tx_data == NULL && rtostwin_ring_count() == 0u);
    }
#endif
    rtostwin_stats.history_overwritten = UINT32_MAX - 1u;
    for (i = 0u; i < RTOSTWIN_RECORD_CAPACITY + 2u; ++i)
        assert(rtostwin_record(0x8000u, i, 0u) == RTOSTWIN_STATUS_OK);
    rtostwin_get_stats(&stats);
    assert(stats.history_overwritten == UINT32_MAX && stats.recorder_dropped == 0u);
    assert(rtostwin_trigger(42u, 0u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_core_service_enter() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_rearm() == RTOSTWIN_STATUS_BUSY);
    rtostwin_core_service_leave();
    assert(rtostwin_get_flight_info(&info) == RTOSTWIN_STATUS_OK && info.state == RTOSTWIN_FLIGHT_FROZEN);
    assert(info.retained_records == RTOSTWIN_RECORD_CAPACITY && info.pre_records == RTOSTWIN_RECORD_CAPACITY - 1u);
    assert(rtostwin_ring_peek_at(info.pre_records, &event) == RTOSTWIN_STATUS_OK && event.id == 0x4001u);
#if (RTOSTWIN_COMPILED_CATEGORIES & 4u) != 0u
    rtostwin_get_stats(&stats);
    assert(rtostwin_isr_enter(1u) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_isr_exit(1u) == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_get_flight_info(&info) == RTOSTWIN_STATUS_OK && info.retained_records == RTOSTWIN_RECORD_CAPACITY);
#endif
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK);
    config.enabled_categories = 0u;
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u, RTOSTWIN_CLOCK_REASON_FREQUENCY) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8000u, 1u, 0u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_count() == 0u);
    if (RTOSTWIN_RECORD_CAPACITY > 1u) {
        assert(rtostwin_trigger(9u, 1u) == RTOSTWIN_STATUS_OK);
        assert(rtostwin_record(0x8000u, 2u, 0u) == RTOSTWIN_STATUS_OK);
        assert(rtostwin_get_flight_info(&info) == RTOSTWIN_STATUS_OK);
        assert(info.state == RTOSTWIN_FLIGHT_POST_TRIGGER && info.post_captured == 0u);
        assert(rtostwin_poll(4u).bytes_submitted == 0u && fake_tx_data == NULL);
    }
    assert(fake_lock_depth == 0u);
    return 0;
}

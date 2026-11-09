#include <assert.h>
#include <stdio.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/flight.h>
#include <rtostwin/port.h>
static uint32_t depth;
static uint64_t now = 100u;
uint32_t rtostwin_port_lock(void) { return depth++; }
void rtostwin_port_unlock(uint32_t saved) { assert(depth == saved + 1u); depth = saved; }
uint64_t rtostwin_port_time_now(void) { return now; }
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data, size_t length)
{
    size_t i;
    assert(depth == 0u);
    assert(rtostwin_rearm() == RTOSTWIN_STATUS_BUSY); /* Active service excludes rearm. */
    assert(rtostwin_record(0x8000u, 999u, 0u) == RTOSTWIN_STATUS_NOT_READY);
    for (i = 0u; i < length; ++i) printf("%02x", data[i]);
    puts("");
    rtostwin_tx_complete(true);
    return RTOSTWIN_STATUS_OK;
}
static void event(uint32_t value)
{ now++; assert(rtostwin_record(0x8000u, value, 0u) == RTOSTWIN_STATUS_OK); }
static void export_capture(uint16_t records)
{
    unsigned i;
    rtostwin_flight_info_t info;
    for (i = 0u; i < 200u; ++i) {
        (void)rtostwin_poll(2u);
        assert(rtostwin_get_flight_info(&info) == RTOSTWIN_STATUS_OK);
        if (info.exported_records == records) {
            rtostwin_status_t result = rtostwin_rearm();
            if (result == RTOSTWIN_STATUS_OK) return;
            assert(result == RTOSTWIN_STATUS_BUSY);
        }
    }
    assert(0 && "bounded capture export did not finish");
}
int main(void)
{
    const rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    unsigned i;
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u, RTOSTWIN_CLOCK_REASON_FREQUENCY) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    for (i = 0u; i < 40u; ++i) {
#ifdef FLIGHT_MIXED_EPOCHS
        if (i == 29u || i == 32u || i == 35u || i == 38u)
            assert(rtostwin_clock_discontinuity(1000000u + i, RTOSTWIN_CLOCK_REASON_FREQUENCY) == RTOSTWIN_STATUS_OK);
#endif
        event(i);
    }
    assert(rtostwin_trigger(7u, 4u) == RTOSTWIN_STATUS_OK);
    for (i = 0u; i < 4u; ++i) event(100u + i);
    export_capture(16u);
    event(200u);
    assert(rtostwin_trigger(8u, 0u) == RTOSTWIN_STATUS_OK);
    export_capture(2u);
    assert(depth == 0u);
    return 0;
}

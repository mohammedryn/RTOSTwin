#include <assert.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/rtt.h>
#include "core/transfer.h"
#include "SEGGER_RTT.h"

static uint8_t ring[RTOSTWIN_FRAME_BYTES + 1u];
static uint32_t depth;
#ifdef WIN32
/* Upstream's Windows simulation locking, in this single-threaded fixture. */
static uint32_t simulation_depth;
void OS_SIM_EnterCriticalSection(void) { simulation_depth++; }
void OS_SIM_LeaveCriticalSection(void) { assert(simulation_depth != 0u); simulation_depth--; }
#endif
uint32_t rtostwin_app_lock(void) { return depth++; }
void rtostwin_app_unlock(uint32_t saved) { assert(depth == saved + 1u); depth = saved; }
uint64_t rtostwin_app_time_now(void) { return 100u; }
int main(void)
{
    uint8_t frame[RTOSTWIN_FRAME_BYTES], before[sizeof(ring)];
    rtostwin_rtt_config_t rtt = RTOSTWIN_RTT_CONFIG_INIT;
    const rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    rtostwin_stats_t stats;
    size_t i;
    for (i = 0u; i < sizeof(frame); ++i) frame[i] = (uint8_t)i;
    rtt.buffer = ring; rtt.buffer_bytes = sizeof(ring);
    assert(rtostwin_rtt_configure(&rtt) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 1u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    assert(_SEGGER_RTT.aUp[1].WrOff == sizeof(frame));
    assert(memcmp(ring, frame, sizeof(frame)) == 0);
    memcpy(before, ring, sizeof(ring));
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 1u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_BUSY);
    assert(memcmp(before, ring, sizeof(ring)) == 0);
    assert(_SEGGER_RTT.aUp[1].WrOff == sizeof(frame));
    _SEGGER_RTT.aUp[1].RdOff = sizeof(frame); /* Simulated probe consumption. */
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    for (i = 0u; i < sizeof(frame); ++i)
        assert(ring[(sizeof(frame) + i) % sizeof(ring)] == frame[i]);
    assert(_SEGGER_RTT.aUp[1].WrOff == sizeof(frame) - 1u);
    rtostwin_get_stats(&stats);
    assert(stats.records_sent == 2u && stats.transport_busy == 2u && depth == 0u);
    return 0;
}

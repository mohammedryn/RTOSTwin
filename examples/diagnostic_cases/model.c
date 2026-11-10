/* Deterministic scheduling models using the real SDK producer.
 * Logical microseconds are assigned by the model, not measured on a CPU. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/events.h>
#include <rtostwin/port.h>
#include "case_identity.h"

static uint64_t now;
static uint32_t depth;
uint64_t rtostwin_port_time_now(void) { return now; }
uint32_t rtostwin_port_lock(void) { return depth++; }
void rtostwin_port_unlock(uint32_t saved) { assert(depth == saved + 1u); depth = saved; }
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data, size_t length)
{
    size_t i;
    assert(depth == 0u);
    for (i = 0; i < length; ++i) printf("%02x", data[i]);
    puts("");
    rtostwin_tx_complete(true);
    return RTOSTWIN_STATUS_OK;
}
static void drain(void)
{
    unsigned i;
    for (i = 0; i < 32u; ++i) (void)rtostwin_poll(8u);
}
static void event(uint16_t id, uint32_t a, uint32_t b)
{
    assert(rtostwin_record(id, a, b) == RTOSTWIN_STATUS_OK);
    drain();
}
int main(int argc, char **argv)
{
    const rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    const uint8_t identity[20] = CASE_FIRMWARE_ID;
    uint32_t finished, blocked = 0u, interrupts = 0u, deadline;
    bool fixed;
    assert(argc == 3);
    fixed = strcmp(argv[2], "after") == 0;
    assert(fixed || strcmp(argv[2], "before") == 0);
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_set_session_id(0x44494147u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_set_build_identity(identity, NULL) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u, RTOSTWIN_CLOCK_REASON_FREQUENCY) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    drain();
    if (strcmp(argv[1], "contention") == 0) {
        /* Low-priority owner holds a resource. The proposed change moves its
         * slow operation outside the resource's critical section. */
        uint32_t release = fixed ? 300u : 8000u;
        deadline = 2000u;
        event(0x8000u, 1u, 0u); /* owner acquired */
        now = 100u; event(0x8001u, 2u, 1u); /* high-priority requester waits */
        now = release; event(0x8002u, 1u, 0u); /* owner releases */
        blocked = release - 100u;
        now += 200u; finished = (uint32_t)now;
    } else {
        uint32_t work = 200u, remaining = work, period = fixed ? 1000u : 100u;
        assert(strcmp(argv[1], "interrupt_storm") == 0);
        deadline = 500u;
        while (remaining != 0u) {
            uint32_t available = period - 80u;
            assert(rtostwin_isr_enter(5u) == RTOSTWIN_STATUS_OK);
            now += 80u;
            assert(rtostwin_isr_exit(5u) == RTOSTWIN_STATUS_OK);
            ++interrupts; drain();
            if (remaining <= available) { now += remaining; remaining = 0u; }
            else { remaining -= available; now += available; }
        }
        finished = (uint32_t)now;
    }
    event(0x8003u, finished, deadline); /* completion and deadline, not a duration assertion */
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK);
    assert(depth == 0u);
    fprintf(stderr, "{\"finished_ticks\":%lu,\"deadline_ticks\":%lu,\"blocked_ticks\":%lu,"
                    "\"interrupt_count\":%lu,\"deadline_missed\":%s,\"configuration_fingerprint\":%lu}\n",
            (unsigned long)finished, (unsigned long)deadline, (unsigned long)blocked,
            (unsigned long)interrupts, finished > deadline ? "true" : "false",
            (unsigned long)RTOSTWIN_CONFIG_FINGERPRINT);
    return 0;
}

#include <assert.h>
#include <stdint.h>
#include "health/runtime.h"
int main(void) {
    uint32_t out=99, elapsed, idle;
    rtostwin_health_counter_sample_t a={100u, 1u, 1000u, 7u, 1000u, 32u, 1u, 2u, 100u, 20u};
    rtostwin_health_counter_sample_t b={200u, 1u, 1000u, 7u, 1000u, 32u, 1u, 2u, 200u, 60u};
    assert(rtostwin_health_delta(32, UINT32_MAX-3u, 5u, 10u, &out) && out==9u);
    assert(!rtostwin_health_delta(32, UINT32_MAX-3u, 5u, 8u, &out) && out==0u);
    assert(rtostwin_health_delta(64, UINT64_MAX-3u, 5u, 10u, &out) && out==9u);
    assert(!rtostwin_health_delta(32, 5u, 5u, UINT64_C(0x100000000), &out));
    assert(!rtostwin_health_delta(32, 5u, UINT64_C(0x100000000), 10u, &out));
    assert(!rtostwin_health_delta(64, 0u, UINT64_C(0x100000000), UINT64_C(0x100000001), &out));
    assert(!rtostwin_health_delta(16, 0u, 1u, 10u, &out));
    assert(rtostwin_health_interval(&a,&b,0u,&elapsed,&idle) && elapsed==100u && idle==40u);
    b.idle_generation=3u;
    assert(!rtostwin_health_interval(&a,&b,0u,&elapsed,&idle) && !elapsed && !idle);
    b.idle_generation=2u; b.counter_epoch=8u;
    assert(!rtostwin_health_interval(&a,&b,0u,&elapsed,&idle));
    b.counter_epoch=7u; b.timestamp=100u;
    assert(!rtostwin_health_interval(&a,&b,0u,&elapsed,&idle));
    b.timestamp=200u; b.idle=150u;
    assert(!rtostwin_health_interval(&a,&b,0u,&elapsed,&idle));
    b.idle=60u; a.total=UINT32_MAX-49u; b.total=50u;
    assert(rtostwin_health_interval(&a,&b,0u,&elapsed,&idle) && elapsed==100u);
    b.timestamp=UINT64_C(0x100000000)+a.timestamp;
    assert(!rtostwin_health_interval(&a,&b,0u,&elapsed,&idle));
    b.timestamp=200u; b.clock_epoch=2u;
    assert(!rtostwin_health_interval(&a,&b,0u,&elapsed,&idle));
    b.clock_epoch=1u; b.counter_hz=999u;
    assert(!rtostwin_health_interval(&a,&b,0u,&elapsed,&idle));
    return 0;
}

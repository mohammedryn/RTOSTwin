# Dedicated nonblocking RTT transport

The RTT adapter copies complete opaque SDK frames into a dedicated SEGGER up-ring.
It does not trim a frame or wait for a debugger. A full ring returns BUSY, leaving
the SDK frame unchanged for retry. A successful copy completes SDK ownership
inline; this measures target-memory acceptance, not probe or host delivery.

Provision the official SEGGER RTT V8.58.0 sources at commit
`4d8feab3150f86f37a9d323ddc88d6cdf5673072`, as recorded in
[dependencies.lock.json](../../dependencies.lock.json). The source is external,
optional, and never downloaded by a normal SDK build. Retain its complete
[upstream license](https://github.com/SEGGERMicro/RTT/blob/4d8feab3150f86f37a9d323ddc88d6cdf5673072/LICENSE.md)
when redistributing source. It is not bundled in the core archive or CLI package.

Compile `sdk/ports/application/port.c`, `sdk/ports/rtt/rtt.c` and upstream
`RTT/SEGGER_RTT.c`. Add upstream `RTT` and `Config` include directories, the SDK
includes, and a copied application binding based on `rtt_bindings.example.h`.
Select that header with `RTOSTWIN_APPLICATION_HEADER`. Supply the application's
monotonic clock and nesting-safe interrupt-state bindings. Compile all RTT users
with one consistent configuration; the verified fixtures set `RTT_USE_ASM=0` to
use the official C implementation across the seven checked core targets.

At task/main-loop startup, reserve a dedicated nonzero up-channel (default1).
Channel0 is reserved for terminal text. Supply a static name and ring of at least
`RTOSTWIN_FRAME_BYTES+1` bytes: RTT leaves one ring byte unused.

```c
#include <rtostwin/rtostwin.h>
#include <rtostwin/rtt.h>
static uint8_t telemetry_ring[RTOSTWIN_FRAME_BYTES + 1u];

rtostwin_status_t configure_rtt(void)
{
    rtostwin_rtt_config_t config = RTOSTWIN_RTT_CONFIG_INIT;
    config.buffer = telemetry_ring;
    config.buffer_bytes = sizeof(telemetry_ring);
    return rtostwin_rtt_configure(&config);
}
```

Configuration succeeds once per reset. A failed upstream configuration can be
retried; replacing a successful configuration is BUSY, so unread data cannot be
silently discarded. The ring/name must outlive the run. Do not call
`SEGGER_RTT_Init`, change this channel's configuration/flags, or write to it from
any other task, IRQ, logger or library afterward. Reserving the channel is an
application obligation; the adapter cannot police direct upstream API calls.

Service through `rtostwin_poll()` from task/main-loop context. The adapter
serializes its submissions under short SDK state locks, then uses the official
[`SEGGER_RTT_WriteSkipNoLock`](https://github.com/SEGGERMicro/RTT/blob/4d8feab3150f86f37a9d323ddc88d6cdf5673072/RTT/SEGGER_RTT.c#L866-L953)
outside the SDK mask. This API returns1 for the complete copy and0 for no copy,
not a byte count. Exclusivity covers the space check, copy and write-offset
publication. Sharing the channel would require every writer to use the same
lock around the entire copy and would change interrupt-latency costs. Ordinary
recording hooks never access RTT.

RTT control-block/default terminal storage and the supplied ring are additional
dependency RAM/flash. They are excluded from the core-only minimal budget.
Startup configuration uses upstream initialization/locking; the steady-state copy
uses no SDK mask over its payload. Cache coherency, memory placement, debugger
visibility and actual latency require target-specific review and measurement.

Run native conformance with `ctest --preset host-debug -R rtt --output-on-failure`.
Set `SEGGER_RTT_PATH` to the clean pinned checkout and `ARM_NONE_EABI_GCC` to the
compiler, then run:

```text
python -m pytest tests/integration/test_rtt_upstream.py -q
```

The actual-source fixture executes full-ring refusal, exact fit, repeated BUSY,
drain and wrapping on the host, and links the real SDK/adapter/SEGGER source for
M0, M0+, M3, M4, M7, M23 and M33. Host-side ring consumption simulates a probe; cross-links do not
execute hardware. CI provisions the same optional dependency explicitly.

Physical capture remains open. Use a probe/tool capable of binary-safe capture
of the selected up-channel, record its exact version/channel and board/cache
configuration, and save unmodified bytes. Feed that export into the common
[capture path](capture.md). Terminal viewers and default channel0 logs cannot
establish a binary capture result. No particular probe tool or hardware capture
has been validated in this run.

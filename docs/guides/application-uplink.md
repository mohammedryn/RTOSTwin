# Sending frames through an existing application connection

The application uplink adapter hands complete opaque RTOSTwin frames to an existing
gateway or connection. It adds no network stack, task, heap allocation or wire
envelope. The application must preserve frame bytes and order, and bound the time
spent submitting a frame. Recording calls only enqueue events; the callback runs
when the application services `rtostwin_poll()`.

Compile `sdk/ports/application/port.c` and `uplink.c` with the SDK archive. Copy
`uplink_bindings.example.h` into the application, supply the monotonic timestamp
and interrupt-state lock/unlock functions, and select it through
`RTOSTWIN_APPLICATION_HEADER`. This uses the existing application port. Configure
one uplink before polling; do not link a second port implementation.

```c
#include <rtostwin/uplink.h>

static rtostwin_status_t enqueue_frame(void *context, const uint8_t *data,
                                     uint16_t length, uint32_t token)
{
    (void)token;
    /* This application function copies every byte into its own bounded queue,
       or returns false without retaining anything. It must never wait. */
    return gateway_try_copy(context, data, length)
        ? RTOSTWIN_STATUS_OK : RTOSTWIN_STATUS_BUSY;
}

void configure_telemetry(void *gateway)
{
    rtostwin_uplink_config_t config = RTOSTWIN_UPLINK_CONFIG_INIT;
    config.submit = enqueue_frame;
    config.context = gateway;
    /* Check the result before starting service. */
    rtostwin_status_t status = rtostwin_uplink_configure(&config);
    application_check_status(status);
}
```

`COPY` is the default. Return OK only after the whole frame is in an independent
application buffer. The adapter then completes the SDK transfer after the callback
returns. This records local copy acceptance. A later gateway disconnect is outside
the SDK's visibility; report it separately in the gateway/capture record.

Use `RTOSTWIN_UPLINK_DEFERRED` for a driver that reads the original span later.
Return OK only when it accepts that exact span, retain the submission token, and
call `rtostwin_uplink_complete(token, success)` after every reader and DMA operation
has stopped touching the bytes. Completion may happen inside the callback or later
from an ordinary IRQ or task. The adapter latches inline completion until the
callback returns OK. Do not call `rtostwin_tx_complete()` directly for this adapter.

BUSY, NOT_READY or any other refused submission retains no pointer and sends no
completion. The SDK keeps the identical frame for retry. Returning a refusal after
reporting inline completion is a contract violation: the adapter returns INVALID
and leaves the SDK frame queued. Unknown callback status values also become
INVALID. The adapter cannot undo an application that violates pointer ownership.

On disconnect, abort the application operation and confirm that no reader/DMA can
access the span before reporting failure. There is no implicit timeout, cancellation
or automatic release. `stop()` and `init()` remain BUSY while accepted bytes are
owned; stopping recording does not cancel an application driver.

Tokens identify attempts, including refused attempts. They are nonzero, never
recycled by configure/init, and reject stale or duplicate completion. After
UINT32_MAX attempts the adapter returns FULL permanently until a process/MCU reset.
Tokens are local ownership guards, not protocol sequence numbers or authentication.
The callback/context must remain valid until the transfer completes. Configuration
is task/main-loop work and is BUSY during submission, transfer or completion.

The SDK lock protects state changes only. The callback and core completion run
outside that mask. The application remains responsible for a bounded, nonblocking
gateway operation and its own synchronization. NMI/fault contexts are unsupported.

Run `ctest --preset host-debug -R uplink --output-on-failure` after building the
unit targets. These tests exercise the real SDK queue/application port, refusals,
copy/deferred/inline completion, stale tokens, failure accounting, reentrancy and
token exhaustion. They do not establish network delivery or hardware DMA timing.
Export the unchanged frame stream from the gateway and use the common
[capture command](capture.md) and host decoder; preserve gateway loss alongside it.

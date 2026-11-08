# Portable API and ABI

The modern C99 SDK target is `RTOSTwin::rtostwin`, with public headers under
`rtostwin/`. It contains no vendor or kernel headers and requires application
port functions at final link. V1 retains its no-argument lifecycle API under
`sdk/compat/v1/`; the two lifecycle implementations cannot share one image.

ABI 1 uses `rtostwin_config_t` with a fixed ABI/size prefix, a compiled
configuration compatibility token and runtime enabled categories. Initialize
with `RTOSTWIN_CONFIG_INIT` from the same installed/configured headers as the
archive. An incompatible ABI, size or token returns `CONFIG_MISMATCH`; categories
outside the compiled mask return `UNSUPPORTED`. Capacities are compile-time.
The token detects common configuration mismatches; it is not a cryptographic
configuration identity. Distribution manifests will carry a full digest.

`init` is task-context configuration work. It resets counters and queued work
only when stopped and no accepted transfer owns storage. Repeated stopped init
is valid; running init returns `BUSY`. `start` and `stop` are idempotent after
initialization; before initialization they return `NOT_READY`. Stop disables new
recording immediately and returns `BUSY` while accepted storage remains owned.
The application must keep the port and completion path alive until release.
Lifecycle and service functions have one task-context owner; applications must
serialize concurrent service/lifecycle callers. Recording and completion may
preempt that owner through the single-core port lock.

The transfer foundation has two fixed frame buffers. A nonaccepted start retains
the exact READY bytes for retry. The backend executes outside the interrupt mask;
ownership is published first so a copying backend may complete inline. Only
`rtostwin_tx_complete` releases accepted storage. Duplicate notifications while
idle have no effect. The backend must deliver exactly one notification per
accepted transfer; a stale duplicate during a later transfer violates the port
contract and cannot be distinguished by this tokenless API. There is no implicit
abort or timeout-based reuse of memory that DMA might still access.

`get_stats` takes a coherent snapshot; NULL is ignored. All fields are saturating
32-bit event/record counts since successful init, never rates. `records_written`
counts published records, `recorder_dropped` unpublished attempts after filtering
(capacity or unusable timestamps; status distinguishes the cause) and
`history_overwritten` replaced pre-trigger records. `records_sent` counts records
in successfully completed backend transfers, without claiming host receipt.
`transport_busy` counts refused service attempts, `transport_failed_frames` and
`transport_failed_records` count accepted transfers completed with failure, and
`clock_discontinuities` counts explicit time epoch breaks. None is an estimate
of exact host packet loss. Decoder diagnostics remain host-side.

The current API implements lifecycle/configuration/stats, clock epochs, application
recording and transfer ownership. Framing/polling, profiles, kernel event families
and failure APIs arrive with their owning tasks, without success stubs.
Native lifecycle and C++ header/link tests prove software behavior, not hardware
timing, DMA cache coherency or a supported board.

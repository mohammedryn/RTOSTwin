# Retained panic integration

Panic capture and retained history are separate, explicit build choices. They are
available in trace, health and flight profiles and default off. For example, set
`sdk.panic_capture = 1` in the CLI project configuration; add
`sdk.retain_history = 1` and optionally `sdk.retain_history_capacity = 16` for
history. The capacity defaults to the recorder capacity and may be 1..65535.
History costs `44 + 40 * capacity` retained bytes plus ordinary runtime state;
the panic slot costs another 256 retained bytes. Publication validates the committed metadata and latest member, then computes
checksums while the recorder lock is held. Fault capture validates at most four
selected members; normal full-history reads validate every member. No
interrupt-mask, CPU, stack or throughput budget is certified.

The application owns its exception vectors, emergency stack, reset policy and
retained RAM. Nothing installs a fault handler. The optional `panic_entry.S`
reads entry MSP, PSP and EXC_RETURN before switching MSP to the aligned linker
symbol `__rtostwin_emergency_stack_top`, then branches to the application's
noreturn `rtostwin_panic_exception_dispatch(msp, psp, exc_return)`. The
application provisions that stack and proves its size and accessibility. The
optional `panic_core.c`, compiled with the actual CMSIS device header and exactly
one of `RTOSTWIN_PANIC_PORT_M0` or `RTOSTWIN_PANIC_PORT_M4`, supplies
`rtostwin_panic_cortex_m_capture`. The enabled SDK package includes these source
files under `share/rtostwin/ports/cortex_m`. Set
`RTOSTWIN_PANIC_CMSIS_HEADER` to the quoted device header when compiling it.
The M0 port reads ICSR but no M4-only or DAP-only fault registers. The M4 port
reads supported status registers and gates MMFAR/BFAR on CFSR validity. It
conservatively leaves extended-frame registers unavailable rather than forcing
lazy FPU state. An application-specific port may provide trusted scalar context
and a proven safe extended frame through `rtostwin_panic_capture` directly.

After normal memory initialization and before enabling the handler, call
`rtostwin_panic_configure` with the nonzero **application firmware** 20-byte ID,
a single accessible `[stack_low, stack_high)` range covering the permitted
exception frames, the correct core and supported register mask. M0 permits only
ICSR (mask `0x80`); the M4 example port uses mask `0xff`. The configured range
must be accessible in the fault state: a numeric address check cannot establish
MPU, bus, memory or stacking health. The capture input pointer and scalars are
trusted application/port data. M4 needs a valid CFSR and no stacking/unstacking
or lazy preservation error before frame registers are read. The generic other
core mode never claims stacked registers. Damaged exception-entry memory may stop
execution before the shim; neither a second fault nor NMI reentry is supported.
The application must guarantee single fault-writer entry and serialize normal
reads, configuration and clear with capture.

The linker examples reserve `.rtostwin_panic` and `.rtostwin_history` as NOLOAD,
outside their data-copy and BSS-zero ranges. Confirm the actual startup code,
map, emergency stack, cache maintenance and reset-domain RAM persistence for the
board. DMB orders CPU stores; it neither cleans a cache nor makes RAM survive a
reset. Capture invalidates the previous marker first and publishes aligned COMT
last. A reset during a new capture may therefore destroy older evidence. CRC
only detects accidental corruption; it is not authentication or a reset-cause
proof. Warm-reset/watchdog retention remains unverified on physical boards;
cold-power retention is not claimed.

`rtostwin_panic_read` validates the frozen 256-byte schema and the configured
application identity and compiled fingerprint before copying to caller-owned
storage. Failure leaves output unchanged. It does not clear the slot; call
`rtostwin_panic_clear` explicitly after preserving evidence. On a new boot, read
old full history before `rtostwin_panic_history_rearm`; rearm starts a new
history lifetime and is required after SDK ring initialization. Rearm and full-history
reads must be serialized with normal recording; rearm while recording is stopped. Full history
read uses caller-owned bounded records with epoch and record schema. Each
record and membership transaction has its own commit and CRC; interrupted or
corrupt membership is unavailable. A rejected mirror, sequence regression or wrap invalidates the
history until rearmed. Inline PANIC history contains at most the newest four
committed records, only if their epochs match the supplied nonzero panic epoch
and all are representable in PANIC schema 1. Last-record-sequence validity is
left clear because committed mirror membership does not prove the last attempted
sequence. If context is unknown, leave it zero and do not invent time or history.
No automatic wire export is installed; the application owns storage or export
of the validated 256-byte body.

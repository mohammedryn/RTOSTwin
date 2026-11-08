# Runtime and integration clarifications

Recorded 2026-11-09 from the user's questions during implementation. These clarify
the intended SDK behavior; they do not claim every feature is implemented.

- RTOSTwin is a library usable in bare-metal and single-core RTOS applications.
  No additional RTOS task is required. An optional worker may service telemetry
  using application-supplied static task/stack storage and an explicit priority.
- Polling means bounded pending work followed by return. It must not wait for
  UART/DMA completion or a receiver, nor suspend the scheduler for transmission.
  BUSY/backpressure returns to the caller; loss is counted when capacity runs out.
  CPU use and short interrupt-masked regions still require measurement. Zero
  overhead and universal timing bounds are not promised.
- The CLI is intended to validate configuration, generate selected bindings and
  build the SDK. Applications retain explicit startup, service, event and
  completion/error connections. Supported RTOS events use adapter hooks; custom
  application events need meaningful calls chosen by the application developer.
- Portability means the shared core can remain unchanged across supported
  Cortex-M targets with appropriate clock, locking and transport bindings. A few
  successful MCU tests do not certify every MCU, peripheral layout or clock/DMA
  configuration. Unknown combinations must fail clearly.
- The user requested a source integration advisor to suggest call locations and
  candidate measurements. Its [separate request](source-advisor-request.md)
  proposes local read-only file/line guidance. Actual bottlenecks require runtime
  observations; automatic firmware rewriting is not part of that proposal.
- Questions during the run should be answered, then the existing implementation
  should resume. Routine decisions remain authorized; commits stay small and
  focused, with explanations in the root commit ledger.

See [current status](../reports/portable-sdk-progress.md),
[port contracts](../architecture/ports.md) and
[the implementation plan](../superpowers/plans/2026-11-08-portable-sdk-implementation.md).

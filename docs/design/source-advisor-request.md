# Source integration advisor request

Recorded2026-11-09 during portable SDK implementation. This extends the original
eight-addition plan; it is not a completed CLI capability.

The user wants the CLI to inspect an application's source, suggest where
RTOSTwin calls are needed, and help find bottlenecks. The user also requires
normal RTOS work to continue without waiting for telemetry transmission.

The proposed first step is a local, read-only advisor. Given an explicit project
root and its build configuration, report file/line evidence for missing SDK
lifecycle/service/completion connections, supported RTOS/ISR hook integration,
and candidate measurement spans around application operations. Prefer actual
compiler/build information over text-only guesses. Record unknown preprocessing,
indirect-call and timing information explicitly. Do not read unrelated files or
send source to external services.

Suggestions must explain their evidence and proposed event semantics. Source
inspection identifies candidates; it cannot establish execution frequency,
worst-case timing or measured bottlenecks. Captured runtime events can later rank
actual measured spans. No automatic firmware rewrite, clock/vector takeover or
claim that instrumentation has zero cost is part of this first proposal.

The existing portable SDK/CLI tasks continue first. The advisor needs its own
small design and verification plan, with fixtures for missing integration,
ambiguous macros, ISR context and misleading static hot-spot guesses. It must
not be advertised as available before implementation and its tests pass.

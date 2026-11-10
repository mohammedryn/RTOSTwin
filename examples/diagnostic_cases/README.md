# Diagnostic reproductions

These examples exercise the actual C SDK producer and the offline CLI. Their
time source is a deterministic native scheduling model. They are useful for
learning the capture flow and testing interpretation; none is a physical MCU
measurement, a measured RTOS scheduling result or hardware validation.

Run from the repository root with native GCC and Python available:

```powershell
python examples/diagnostic_cases/run_models.py --output build/diagnostic-run-1 --compiler gcc
python -m pytest tests/integration/test_diagnostic_cases.py -q -p no:cacheprovider
```

Use a new output directory for each run. The runner builds with strict warnings
and assertions, then saves four directories: `contention-before`,
`contention-after`, `interrupt_storm-before`, `interrupt_storm-after`. Each has
`raw.bin`, `evidence.json`, `report.txt` and `trace.json`. No captures or compiled
outputs are added to the source tree. `recipe.json` saves the compiler driver hash
and version, flags, source hashes, the declared application firmware ID and executable
hash. Compiler subprocesses, system headers and environment are not fully identified.
The ID hashes the source/config/compiler recipe; it is not an authenticated
release, an MCU image or proof of hardware execution. The SDK archive ID is
explicitly unknown in this direct-source native build. The compiled SDK
configuration fingerprint appears in the evidence and BUILD metadata.

The executable writes raw frame bytes to stdout and a separate model result to
stderr. The test compares their independent values: completion tick and deadline
arguments, frame/record continuity and IRQ counts. The model result does not use
the decoded stream to calculate its answer. Its logical ticks are assigned by
the model, so agreement checks encoding and analysis rather than clock accuracy.

Four reviewed raw software captures and their source/model receipt are retained
under [2026-11-10-native-diagnostics](../../evidence/portable-sdk/2026-11-10-native-diagnostics/receipt.json).
Those fixed bytes show the described logical results. The receipt records their
hashes and the exact declared project inputs; hardware evidence remains absent.

## Resource contention and proposed fix

A low-priority owner acquires resource 1 at logical tick 0. A high-priority
requester waits at tick 100. Before the change, the owner holds the resource
through an 8000-tick slow operation. Moving that operation outside the critical
section changes the release to tick 300. The requester needs another 200 ticks
after release, with an absolute deadline of 2000.

| Model | Blocked ticks | Completion | Deadline missed |
| --- | ---: | ---: | --- |
| Before | 7900 | 8200 | yes |
| After | 200 | 500 | no |

Application events are `0x8000` owner acquired, `0x8001` requester waiting,
`0x8002` owner released and `0x8003` completion/deadline. These are a model's
application annotations, not automatically inferred mutex ownership. This is not
a kernel priority-inheritance demonstration. For a physical case, instrument
the actual mutex take/give and task scheduling, record a separate deadline GPIO
or timer measurement, and establish whether the application's critical-section
change preserves its resource invariants.

## Interrupt storm and proposed fix

The model starts with 200 ticks of application work and a deadline at tick 500.
Each IRQ consumes 80 ticks. A 100-tick IRQ period leaves only 20 ticks per cycle
for the task. Reducing the interrupt source rate to a 1000-tick period leaves
920 ticks, allowing the task to finish after the first interrupt.

| Model | IRQs before completion | Completion | Deadline missed |
| --- | ---: | ---: | --- |
| Before | 10 | 1000 | yes |
| After | 1 | 280 | no |

The trace contains real SDK ISR enter/exit records for IRQ 5 and an application
completion annotation. This is logical single-core accounting, without measured
ISR entry overhead, RTOS tick effects or a physical interrupt controller. A board
case must also prove that rate reduction preserves device service/data integrity
and compare independent GPIO/timer evidence before and after the change.

## Retained fault evidence software flow

```powershell
python examples/diagnostic_cases/run_fault_model.py --output build/fault-run-1 --compiler gcc
python -m pytest tests/integration/test_fault_diagnostic.py -q -p no:cacheprovider
```

This separate native case calls the actual SDK capture/read/history code. A
modeled Arm basic frame has PC `0x08001235`, LR `0x08001001` and application reason
42. One actual recorder event enters independently retained history. Assertions
reject calls to ordinary port locking/time/transport while the capture model is
in its fault context. Reinitialization and configuration then exercise normal
rebinding in the same process. Reading under a different firmware identity is
rejected without changing the caller's bytes; matching configuration reads the
body and its one history record. Explicit clear makes subsequent reads fail.

Normal application code serializes that validated body with the repository's
private frozen-v2 C helpers into three PANIC chunks. The output directory keeps
the actual raw bytes, source/driver recipe, separate expected model values and a
report. The test also removes the final chunk and checks that no partial panic
is exposed. This demonstrates a normal application export; it does not add an
installed automatic transport API or call a transport from fault context.

The reviewed [raw stream, recovered body and receipt](../../evidence/portable-sdk/2026-11-10-native-fault/receipt.json)
retain the actual 582 stream bytes and 256 recovered body bytes from this model.
Native stack addresses may vary between runs; the fixed receipt hashes describe
those saved bytes rather than promising identical physical addresses.

No exception, watchdog, process restart or physical reset occurs. PC/LR are
modeled inputs, not executed native instruction addresses; fault timestamp is
explicitly unknown. The source recipe's application ID does not identify a
linked MCU ELF. These limitations are retained in `evidence.json` as well as here.

## Physical fault/watchdog recovery gate

Native rebinding cannot prove a safe physical fault entry or retained RAM.
The required board case must identify the exact linked ELF and
configuration, reserve retained memory outside startup clearing, cause a known
fault or watchdog reset, preserve raw bytes across reset, reject stale firmware
identity, and compare PC/LR/reset evidence with the debugger and reset controller.
Until those results exist, the physical fault case and before/after demonstrations
remain open release gates. See [offline analysis](../../docs/guides/offline-analysis.md)
for what the current decoder can establish from a validated panic capture.

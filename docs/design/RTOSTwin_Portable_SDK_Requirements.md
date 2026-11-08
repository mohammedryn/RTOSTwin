# RTOSTwin portable SDK requirements

Recorded: 2026-11-08.

**Execution documents:** the user subsequently requested a complete PRD and plan
with repository cleanup first. Use the [PRD](../superpowers/specs/2026-11-08-portable-sdk-prd-design.md),
[implementation plan](../superpowers/plans/2026-11-08-portable-sdk-implementation.md)
and [next-chat handoff](../PORTABLE_SDK_HANDOFF.md) as the redesign authority.
This file retains the conversation requirements and earlier proposal context.

## Status and authority

The user accepted the portable SDK direction discussed in this conversation and
asked to retain those requirements. They additionally requested a CLI that lets
users select required peripherals and generates a hardware definition for the
SDK. This document preserves those product requirements.

The generation boundaries and workflow below are recommendations for discussion,
not an approved implementation design. Example commands, filenames, configuration
syntax and new APIs are illustrative; they do not exist as implemented features.
No numerical CPU, flash or RAM guarantee has been established.

The implementation baseline remains the active code under `vnv_final/`. See
[the architecture reading record](../reports/Architecture_Context_2026-11-06.md)
for the current implementation, evidence and correctness findings. Current user
ownership covers the full embedded side; the existing Python/dashboard work was
not implemented by the user. Ponytail must remain unused unless explicitly
activated by the user.

## Accepted product direction

- A portable FreeRTOS runtime diagnostics and flight-recorder SDK for Cortex-M.
- Vendor-independent core and stable public C API; STM32CubeIDE is not a build
  requirement. Existing STM32 integration can become one example/port.
- Command-line cross-compilation with documented compiler, CPU/FPU/ABI, FreeRTOS
  version/configuration, platform ports and feature selections.
- Source integration and target-specific static-library packaging, with matching
  headers/configuration and a build manifest. No universal binary compatibility
  claim across arbitrary applications or toolchains.
- Small explicit interfaces for timestamps, synchronization, transport and
  optional retained storage. Do not require DWT, ITM, SWO or an FPU.
- No dynamic allocation required by the SDK; no mandatory additional RTOS task.
  Application-driven bounded draining is supported; a worker adapter is optional.
- Short bounded event-recording paths without formatting, allocation, blocking
  transport waits or expensive full-task inspection.
- Compile-time feature selection, event filtering, configurable fixed buffers,
  explicit limits and documented behavior when capacity is exceeded.
- Optional health sampling, task/ISR/synchronization tracing, triggered recent
  history and fault/reset evidence. Each capability has a documented cost and
  integration requirement; enabling every capability is not the minimal profile.
- Decoder recovery after loss, correct DMA ownership, honest CPU accounting and
  other current correctness issues precede expansion of compatibility claims.
- Low-rate health data and high-rate event recording are distinct operations.
  Costly stack/task inspection is configurable and kept out of recording hooks.
- Transport choices include UART and extensible adapters such as RTT or SPI.
  A first release can select one transport at a time. SPI requires a complete
  peer, controller/target role, framing and readiness contract.
- Remote delivery uses an application-owned connection or gateway. The SDK does
  not create internet connectivity; instrumentation must be present in firmware.
- Host decoding/reporting and optional existing trace viewers are sufficient;
  a custom dashboard/Grafana stack is not the focus of this redesign.
- Hardware validation on meaningfully different targets from at least two
  vendors, with build-only and hardware-tested support clearly distinguished.
- Reproducible measurements: linked flash delta, total incremental RAM including
  stacks/buffers/RTOS dependencies, event cost, interrupt-masked duration,
  application deadline impact, sustainable throughput and overload behavior.
- Demonstrated investigations of scheduling/resource contention, interrupt-driven
  timing failures and a crash/reset, checked against independent evidence.

## New requested capability: CLI hardware definitions

The user can declare the peripheral resources that RTOSTwin may use. The CLI
validates what it can establish, generates a hardware binding/definition and
builds the selected SDK configuration.

Separate these inputs:

1. Target/toolchain: exact MCU/package or a custom board profile, CPU, compiler,
   ABI, SDK/driver versions and FreeRTOS configuration.
2. Resources: timestamp source, transport instance, ownership, relevant timing,
   pins, clocks, interrupts and DMA settings supported by the chosen backend.
3. Recorder policy: enabled events, sampling rates, memory limits, drain budgets
   and overflow policy.

Core selection determines instruction compatibility. It cannot determine a
device's peripheral register layout, board wiring, pin multiplexing, clock tree,
DMA routes or the application resources already in use.

### Recommended generation modes

**Application-owned bindings (recommended default):** the application initializes
its hardware and supplies drivers/handles/callbacks. Generated code binds those
services to the portable SDK without resetting or reconfiguring peripherals.
Existing UART use requires exclusive ownership or a documented application
arbiter/framing scheme; sharing a handle alone is not safe coexistence.

**SDK-owned resources (optional):** for an explicitly supported MCU/board/backend,
the user grants ownership of specified resources. Generate initialization from
reviewed device-specific templates with validated parameters. Do not silently
change system clocks, SysTick, vector tables or application peripheral setup.

An additional CMSIS-Driver adapter may reuse available standardized peripheral
drivers. This remains an adapter choice, not a requirement that every target
provides a CMSIS-Driver implementation.

### Proposed workflow and outputs

```text
rtostwin configure --interactive
rtostwin validate --config rtostwin.toml
rtostwin generate --config rtostwin.toml
rtostwin build --config rtostwin.toml
```

Suggested generated artifacts:

```text
generated/
  rtostwin_config.h       recorder policy and configured capacities
  rtostwin_hw.h           selected binding declarations/definitions
  rtostwin_hw.c           adapters and optional reviewed initialization
  rtostwin_manifest.json  normalized configuration and version provenance
  resource-report.txt    claimed resources, validation coverage and estimates
```

The C sources compile into the firmware. TOML/JSON parsing and device databases
stay on the host. A standalone hardware header cannot substitute for a driver
implementation or correct hardware initialization.

Generated source is deterministic for pinned inputs/templates, reviewable, and
separate from user-owned source. Regeneration must not overwrite application
code. Emit actionable integration steps for callbacks and RTOS trace hooks.

### Validation and support boundaries

- Supported profiles check peripheral availability and supported operating modes.
  Validate package pins, alternate functions, clock-derived timing and DMA/IRQ
  routes only where a sufficiently complete reviewed model is available.
- Detect conflicts among declared resources, including imported application
  reservations if supported. Do not claim to detect undeclared application use.
- Check FreeRTOS interrupt-priority constraints where callbacks use RTOS APIs.
  Document supported task/ISR nesting contexts and fault/NMI limitations.
- Check timestamp width, rate, wrapping and sleep/clock-change behavior. A
  timestamp source's declared frequency is a contract that needs verification;
  a compiler cannot prove an application's runtime clock setup.
- Validate DMA-accessible memory/cache/alignment requirements for the chosen
  device, stable buffer ownership, transfer completion and error handling.
- For SPI, require role, peer protocol, clocking, chip-select/readiness behavior
  and an actual capture path; an SPI peripheral selection alone is insufficient.
- For unknown devices, allow a custom port and generate an explicit template.
  Report hardware validation as unavailable. Unimplemented required functions
  must fail the build/link instead of silently succeeding or guessing registers.
- Use versioned schemas, pinned templates/backends and a build/configuration
  manifest. Reuse verified vendor metadata where useful; do not infer a complete
  working driver merely from a register description.

### Footprint and runtime constraints

Generate only selected bindings/backends. Prefer compile-time/link-time binding
for fixed targets. The generator itself consumes no MCU RAM/flash; generated
code, selected drivers and retained metadata do have a measurable cost.

Report resources from linked example/application firmware and measured runtime,
not archive file size or a generic MCU-wide percentage. Build-time memory gates
and event-rate budgets should be configurable. Small buffers reduce retained
history; finite buffers cannot guarantee lossless operation under arbitrary load.

## Evidence and prior art for generation

- [Zephyr devicetree bindings](https://docs.zephyrproject.org/latest/build/dts/bindings-intro.html)
  demonstrate schema validation and generated C definitions. This supports the
  approach without requiring a migration to Zephyr or adoption of all devicetree.
- [Arm CMSIS-Driver USART](https://arm-software.github.io/CMSIS_6/main/Driver/group__usart__interface__gr.html)
  separates peripheral APIs/instances from device-family driver implementations.
- [CMSIS-SVD](https://open-cmsis-pack.github.io/svd-spec/latest/index.html)
  supplies register descriptions. A production driver and board integration still
  require device-specific behavior and configuration knowledge.

## Decisions still open

Exact CLI syntax/language, configuration schema, initial driver backends/boards,
support-matrix scope, profile budgets, timestamp/locking algorithms, trace format
extensions and resource ownership interfaces require a subsequent design.
No SDK/generator implementation, protocol change or commit is authorized merely
by this requirements record.

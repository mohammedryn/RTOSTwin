# RTOSTwin

Runtime diagnostics for FreeRTOS firmware, with a C telemetry agent and an optional Python metrics bridge.

![RTOSTwin overview](docs/assets/image.png)

## Current status

The portable SDK and host CLI are implemented on `feat/portable-sdk`; see the
[current progress and hardware limits](docs/reports/portable-sdk-progress.md).
The new [project integration workflow](docs/guides/project-integration.md)
offers local scanning, reversible CMake integration and an interactive terminal
workspace. PlatformIO scanning is available; automatic Teensy integration is
still an open adapter/build-system task.

The existing STM32F401RE compatibility implementation lives in `sdk/compat/v1/`.
Its frozen protocol v1 and runtime behavior remain separate from the modern SDK
described in the [PRD](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md).

Historical NUCLEO-F401RE captures and reports remain under [evidence](evidence/) and [reports](docs/reports/). They describe the builds and conditions recorded at the time; they do not establish the resource costs or correctness of a future portable SDK. See the [compatibility boundary and known issues](docs/architecture/compatibility-baseline.md).

## Build and test the existing code

Use Python 3.11+, GCC, CMake 3.24+ and Ninja. Follow the [dependency guide](docs/guides/dependencies.md) to provision tools and optional bridge dependencies.

From the repository root:

```text
python tools/run_legacy_tests.py
cmake --preset host-debug
cmake --build --preset host-debug
ctest --preset host-debug --no-tests=error
python -m pytest host/bridge/tests -q -p no:cacheprovider
python tools/check_repository.py
```

The native runner and CMake consume the same explicit [source manifest](tools/legacy_test_manifest.json). They execute eight existing C suites with strict warnings and assertions enabled. These are host tests with mocks, not a firmware cross-build or DMA/hardware certification.

## Use the compatibility implementation

- [STM32 firmware integration](docs/guides/embed_rtostwin_in_stm32.md)
- [Bridge and binary-safe mock demonstration](docs/guides/legacy-quick-start.md)
- [Optional Prometheus/Grafana integration](integrations/metrics/README.md)
- [Frozen v1 wire contract](docs/protocol/v1.md)

The metrics stack is optional. Building the native tests does not start containers or require a dashboard.

## Repository layout

```text
sdk/compat/v1/       existing MCU implementation, API and configuration
host/bridge/        optional Python decoder, analysis and exporters
protocol/v1/        canonical wire constants and frozen fixture bytes
examples/legacy/    illustrative FreeRTOS applications
tests/legacy_c/     eight native C suites, mocks and isolated test configs
integrations/metrics/  optional Compose and provisioning assets
cmake/              baseline build wiring
tools/              tests, repository checks and STM32 audit helpers
docs/               guides, architecture, requirements and reports
evidence/           preserved raw proof and separate migration results
archive/            historical requirements, sources and review material
```

See the [layout guide](docs/architecture/repository-layout.md) and [complete migration record](docs/architecture/repository-migration.md). There is one active compatibility implementation. Historical copies are excluded from normal builds and tests.

## Development status and evidence

- [P0 cleanup verification and next task](docs/reports/portable-sdk-progress.md)
- [Portable SDK PRD](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md)
- [SDK implementation plan](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md)
- [Execution handoff](docs/PORTABLE_SDK_HANDOFF.md)
- [Architecture review before migration](docs/reports/Architecture_Context_2026-11-06.md)
- [Historical STM32 validation](docs/reports/Objective_1_STM32_Validation_Report.md)
- [Historical hardware integration report](docs/reports/hardware_validation_2026-05-10.md)

The original source revisions, historical reports and raw captures are preserved. No repository license or third-party redistribution grant is invented by this cleanup; dependency provenance and release packaging remain explicit later gates.

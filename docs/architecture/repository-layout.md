# Repository layout

RTOSTwin separates embedded library code, host tools, protocol contracts, application examples, optional integrations and verification.

| Directory | Responsibility |
|---|---|
| `sdk/compat/v1/` | Sole active existing MCU implementation; STM32/FreeRTOS coupling remains explicit |
| `sdk/compat/v1/include/` | Existing public lifecycle header |
| `sdk/compat/v1/config/` | Baseline defaults and user-copy template, separate from public headers |
| `host/bridge/` | Optional existing Python bridge and its tests |
| `protocol/v1/` | Canonical frozen header and independent fixture bytes |
| `examples/legacy/` | Application sketches, not complete board firmware projects |
| `tests/legacy_c/` | Native suites, mock headers and per-test configuration |
| `integrations/metrics/` | Optional metrics deployment; one provisioned dashboard |
| `cmake/`, `tools/` | Explicit build/test manifests and maintenance utilities |
| `docs/` | Current guides, architecture, planning and separately identified history |
| `evidence/` | Immutable old captures and distinct new verification records |
| `archive/` | Superseded source, requirements, ownership records and review material |

The future portable API/core, RTOS adapters, platform ports, CLI and hardware catalog will be introduced by their owning SDK tasks. Empty placeholders are not created during cleanup. The future portable implementation must use a separate target/API contract from v1; identical lifecycle symbols must never be linked twice.

Build output belongs in ignored `build/` or `dist/` locations. Captures intentionally retained as evidence are versioned explicitly. Personal files, local environments, editor data and existing ignored notes are not product source and are not moved by structural cleanup.

Old locations are recorded in the [migration record](repository-migration.md). Historical documents retain their original wording and may contain former paths; use that map rather than treating them as current instructions.

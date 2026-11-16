# RTOSTwin

See what your embedded firmware does while it runs.

RTOSTwin records events inside bare-metal and FreeRTOS applications, streams them to your computer, and turns saved captures into reports and timelines. Use your application's connection, such as UART, without a dedicated debug probe for telemetry.

[Integration guide](docs/guides/project-integration.md) · [CLI reference](docs/guides/cli.md) · [Current support](#current-support)

## What you can do

- Inspect an existing project and import supported build settings.
- Integrate through guided setup or choose settings manually.
- Review changes before applying them, with backups and an undo command.
- Record application events and supported FreeRTOS task activity.
- Save raw telemetry, check for lost data, and analyse captures offline.
- Export timelines for Perfetto. Optional SDK features add memory observations, synchronization events and retained crash records when explicitly configured.

The project includes a C SDK for the device and a Python CLI for your computer. The CLI runs locally and does not upload project source or require an AI service.

## Get started

You need Python **3.11+**, a firmware project that already builds, and its usual compiler and build tools. Automatic integration currently supports the CMake layouts described below. See the [dependency guide](docs/guides/dependencies.md) for firmware dependencies and toolchain setup.

### 1. Install

```sh
git clone https://github.com/mohammedryn/RTOSTwin.git
cd RTOSTwin
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```sh
# Linux / macOS
. .venv/bin/activate
```

Then install and open the workspace:

```sh
python -m pip install -e ".[terminal,capture]"
rtostwin
```

The terminal extra adds completion and session history to the interactive workspace. The capture extra adds serial-port support. Ordinary CLI commands also work without the terminal extra.

### 2. Integrate your project

Inside the workspace, replace these paths with your own:

```text
/project "D:/MyFirmware"
/scan --build-dir "D:/MyFirmware/build"
/integrate --build-dir "D:/MyFirmware/build" --apply
```

Use an existing configured application build with `CMAKE_EXPORT_COMPILE_COMMANDS=ON`. Scanning reads settings; it does not execute your build scripts. Guided setup imports known choices and asks about missing settings, available hardware resources and suitable startup/service locations.

Review the displayed changes before confirming. Without `--apply`, integration only previews them. Use `/manual` instead of `/integrate` to choose settings explicitly. Keep the SDK checkout available: generated build wiring refers to it.

- **Bare metal:** record application events; add `--heartbeat` for a simple initial stream. Add event calls where you want to observe application behavior.
- **FreeRTOS:** add `--observe scheduler` for the supported task hooks. Select the actual kernel, port and configuration when prompted. Initialize recording before task creation.

An application-owned connection requires real timestamp, interrupt lock/unlock and nonblocking transmit callbacks. The reviewed F401 UART binding can generate its specific hardware setup after you confirm clocks and resource ownership. Follow the [integration guide](docs/guides/project-integration.md) for either path.

### 3. Build, flash and capture

```text
/build "D:/MyFirmware/build"
/status
```

Flash the firmware using your project's normal tool. Connect its configured telemetry interface to your computer, then capture and inspect the stream:

```text
/capture --port COM7 --baud 921600 --duration 12 --output "D:/captures/run-001"
/report --input "D:/captures/run-001"
```

Use the actual port and firmware baud rate. Create the parent capture directory first; each run needs a new output directory. On Linux or macOS, use the corresponding serial-device path.

Captures preserve raw bytes and diagnostics. Check reports for decoding errors, sequence gaps and device-reported loss. A successful build alone does not verify the running firmware or its telemetry connection.

## Workspace commands

| Command | Purpose |
| --- | --- |
| `/project PATH` | Select an application directory |
| `/scan` | Inspect project settings |
| `/integrate` | Guided integration; preview or apply supported changes |
| `/manual` | Integration with explicit setting choices |
| `/configure` | Create a standalone hardware configuration |
| `/build PATH` | Build an existing application build directory |
| `/capture` | Save a telemetry stream |
| `/report` | Analyse a saved capture |
| `/status` | Inspect integration state |
| `/undo` | Restore originals if integrated files are unchanged |
| `/help`, `/exit` | Show commands or close the workspace |

Use `rtostwin --help` for scriptable commands and the [CLI guide](docs/guides/cli.md) for additional tools. Flashing remains a separate step.

## Current support

RTOSTwin is under active development. Support depends on the board, kernel, transport and project layout, not just the processor name.

| Area | Available today |
| --- | --- |
| Bare metal | Application events through supported SDK ports and bindings |
| Automatic integration | Supported literal CMake executable targets and recognizable startup/service loops |
| FreeRTOS adapter | Reviewed single-core FreeRTOS **11.1.0** configuration |
| Automatic F401 UART binding | Reviewed NUCLEO-F401RE setup with explicit clock checks and resource grants |
| Other Cortex-M applications | Manual port/binding work or existing application callbacks; board validation required |
| PlatformIO | Configuration scanning; automatic build integration is unfinished |
| Teensy / Arduino | Automatic integration and a Teensy transport recipe are unfinished |
| CPU, stack, heap, synchronization, interrupts and faults | Feature-specific setup; guided integration does not wire every observation automatically |
| SPI and RTT | SDK paths with separate setup and hardware requirements; not universal laptop capture interfaces |

Existing trace hooks, interrupt handlers and drivers may need explicit composition. Unknown or conflicting settings are reported rather than silently replaced. Undo refuses to overwrite files changed after integration.

### Validation and performance

Generated F401 FreeRTOS integration has been exercised on hardware. One recorded 12-second run decoded **48,460 events without reported gaps or device loss**, using 2 Mbaud and the buffer/service settings in the [integration report](docs/reports/guided-integration-2026-11-14.md).

That result applies to the recorded setup. It does not certify another board, workload or transport. The under-1% CPU target and complete timing, stack and resource bounds remain open. See [current progress and measurements](docs/reports/portable-sdk-progress.md) before making performance assumptions.

## Documentation

| Task | Guide |
| --- | --- |
| Integrate an existing application | [Project integration](docs/guides/project-integration.md) |
| Set up task hooks and health sampling | [FreeRTOS integration](docs/guides/freertos-integration.md) |
| Use an existing application connection | [Application uplink](docs/guides/application-uplink.md) |
| Capture and inspect telemetry | [Capture](docs/guides/capture.md) · [Offline analysis](docs/guides/offline-analysis.md) |
| Build SDK packages and reference firmware | [CLI](docs/guides/cli.md) · [Building](docs/guides/building.md) |
| Configure crash evidence | [Panic retention](docs/guides/panic-retention.md) |
| Understand device/host data | [Protocol v2](docs/protocol/v2.md) |
| Use the older implementation | [Compatibility quick start](docs/guides/legacy-quick-start.md) |

The optional [metrics integration](integrations/metrics/README.md) provides the compatibility bridge's Prometheus/Grafana setup. It is not required for the modern capture/report workflow.

## Development

Provision Python, pytest, a host C compiler, CMake 3.24+ and Ninja using the [dependency guide](docs/guides/dependencies.md). From the repository root:

```sh
python tools/run_legacy_tests.py
cmake --preset host-debug
cmake --build --preset host-debug
ctest --preset host-debug --no-tests=error
python -m pytest -q -p no:cacheprovider
python tools/check_repository.py
```

Host tests and cross-compilation complement physical board testing; they do not replace it. See the [commit ledger](commit_legder.md) for changes and their recorded validation.

```text
sdk/                 Device SDK, ports and FreeRTOS adapter
host/cli/            Project integration, capture and analysis
host/bridge/         Optional compatibility decoder and metrics exporters
hardware/            Hardware profiles and binding templates
protocol/            Versioned wire formats
examples/            Reference firmware and integration examples
docs/                Guides, architecture and validation reports
tests/               Software verification
tools/               Build, measurement and repository checks
evidence/            Preserved measurements and captures
archive/             Historical material excluded from active builds
```

The older SDK in `sdk/compat/v1/` uses a separate API and protocol. Do not mix its integration instructions with the portable SDK. See the [repository layout](docs/architecture/repository-layout.md) for details.

## License

This repository does not currently declare a project-wide license. Third-party dependencies retain their own licenses and notices; see the [dependency guide](docs/guides/dependencies.md#pinned-firmware-dependencies).

# Integrate an existing application

RTOSTwin can inspect a project locally, import supported build settings and
prepare reversible changes. Automatic source integration currently supports
literal CMake executable targets. PlatformIO environments can be inspected;
PlatformIO/Arduino/Teensy build injection and a Teensy transport recipe are not
implemented. A portable SDK does not imply a driver for every board.

Install from the repository with Python 3.11 or later:

```text
python -m pip install -e ".[terminal,capture]"
rtostwin
```

The optional terminal extra provides thin prompt rules, completion and session
history. Supported image terminals also show a compact light-green ring logo,
drawn from the [Figma Orbit Mark](https://www.figma.com/design/aWuKuHk9ByLvYh1Z2PMwnQ?node-id=2-2)
using the exported SVG and transparent PNG poses. Hovering turns the three
rings independently while the centre stays fixed; leaving returns them to rest.
The 0.7-second easing and ring angles follow the supplied Figma hover variant.
It targets approximately 72 pixels
and preserves its aspect ratio using the terminal's reported cell dimensions.
No image-support acknowledgement, narrow/short terminals or disabled color
produce a compact text header.

For VS Code 1.110 or later on Windows, enable these settings and open a **new**
integrated terminal (GPU acceleration must remain `auto` or `on`):

```json
"terminal.integrated.enableImages": true,
"terminal.integrated.windowsUseConptyDll": true
```

These requirements come from the [VS Code image support documentation](https://code.visualstudio.com/updates/v1_110).
The runtime probes VS Code/Kitty before sending PNGs. `RTOSTWIN_GRAPHICS=off`
disables graphics; `RTOSTWIN_GRAPHICS=kitty` requests the same capability probe
in another compatible terminal. It never forces unsupported image output.
Hover requires terminal mouse-move reporting. The assets are packaged with the
CLI; Figma, a browser and network access are not runtime dependencies.
Use Shift while selecting terminal text, or set `RTOSTWIN_NO_MOUSE=1` to retain
native selection and disable logo mouse capture. A rotating asterisk and elapsed time accompany
active scans, integration, builds, captures and reports. Motion pauses for input
and stops on completion or cancellation; use `RTOSTWIN_NO_ANIMATION=1` to disable
it. Plain, redirected and NO_COLOR output stays static. The live header redraws
inside the prompt and is removed on acceptance, keeping banners out of command
history. The workspace preserves
the terminal background and scrollback. The CLI also works without the extra.
With redirected input, bare `rtostwin`
prints help. `rtostwin shell --project PATH` explicitly opens the workspace.

```text
/project "D:/my-firmware"
/scan --build-dir "D:/my-firmware-build"
/integrate --build-dir "D:/my-firmware-build" --apply
/status
```

Guided mode imports a unique literal target, source entry and supported startup
and service anchors, and confirmed CPU/ABI/FPU facts from the selected build.
It displays ambiguity and asks about missing choices. It never establishes
bare metal merely because an RTOS header was not found. Use the actual configured
build directory with `CMAKE_EXPORT_COMPILE_COMMANDS=ON`; scanning never configures
or executes the application. External build metadata may be selected explicitly;
external dependency source trees are not traversed.

`/manual` selects every applicable setting explicitly for project integration.
`/configure` retains the standalone hardware-configuration wizard. The corresponding
scriptable commands are:

```text
rtostwin scan --project APP --build-dir BUILD --json
rtostwin integrate --project APP --interactive --build-dir BUILD --apply
rtostwin integrate --project APP --manual --apply
rtostwin integrate --project APP --status
rtostwin integrate --project APP --undo
```

Without `--apply`, integration only previews. With `--apply`, it shows the exact
diff and asks before changing files; `--yes` explicitly bypasses that question.
Use `--save-plan new-plan.json` to retain a hash-bound transaction and
`--from-plan new-plan.json --apply` to apply it later. Stale inputs are refused.
JSON output requires explicit flags and `--yes` for mutation, with no wizard
prompts. No command uploads project source or invokes a language model.

## Supported bindings and observations

The `application` binding connects existing timestamp, saved-mask lock/unlock
and nonblocking whole-frame transmit callbacks. It generates their SDK wrappers,
build wiring and startup/service calls. It does not create placeholder callbacks
that pretend to transmit. Callback prototypes and completion ownership remain
the contracts in [generated bindings](generated-bindings.md) and
[application uplink](application-uplink.md).

The `f401-uart` binding generates the reviewed NUCLEO-F401RE DWT/USART2 DMA path
for an explicitly verified 84 MHz core and 42 MHz APB1 clock. Grant PA2, USART2,
DMA1 stream 6, both interrupts and DWT only when available. Existing driver/IRQ
definitions require explicit composition and are refused. Provide an existing
independent `volatile uint64_t` millisecond count or `uint64_t(void)` guard; the
application owns system-clock setup and the tick. This recipe does not configure
an arbitrary STM32 clock tree or a different pin mapping.

`--observe scheduler` composes task create/delete/switch/ready/delay hooks for
the reviewed single-core FreeRTOS 11.1.0 kernel. Select the application-local
FreeRTOSConfig.h, actual kernel and port directories, and existing CMake kernel
target. Grant exclusive use of trace-number fields. Existing trace macros are
refused rather than replaced. Initialization must run **before task creation**;
hidden startup helpers must obey that contract too. Queue/mutex, stack/CPU/heap,
ISR and fault instrumentation are not automatically inserted by this recipe.

For a custom binding, provide an ISR-context predicate for these scheduler
hooks. The F401 binding generates one using CMSIS. No extra task or heap is
required: an existing task/main forever loop services the recorder. Conditional,
macro-generated, line-spliced, assertion-wrapped or ambiguous entry sites are
refused; unsupported layouts need an explicit integration site.

Application-only mode defaults to the minimal profile (16 records, 128-byte
frames, four records per service). Scheduler mode defaults to 64 records,
512-byte frames and a 16-record budget. `--record-capacity`, `--frame-bytes`,
`--poll-budget` and `--baud` expose those costs. These are integration defaults,
not changes to existing application compiler optimization or task frequency.
They do not establish the SDK CPU/resource release targets.

## Build, stream and undo

`--verify-build --build-dir BUILD` builds the existing application after apply,
checking that its cache belongs to that exact project. It does not flash or
claim runtime success. In the workspace, use `/build BUILD` separately. Capture
and inspect the real stream:

```text
rtostwin capture --port COM11 --baud 2000000 --duration 12 --output new-capture
rtostwin report --input new-capture
```

Busy scheduler workloads can exceed serial bandwidth or the service budget.
Increasing a buffer only postpones sustained overload. Check diagnostics,
sequence gaps, metadata state and device LOSS, and tune the transport and
service rate for the actual application. A 1 kHz RTOS tick is not itself an
event count or a CPU utilization measurement.

The manifest and original-byte backups live under `.rtostwin/`. Undo restores
exact originals only when all integrated files and backups still match. Do not
edit files or run another build/configuration writer during apply/undo: arbitrary
editors do not participate in the transaction lock. Modified files and interrupted
journals require investigation; no force overwrite or automatic replay is offered.
Preserve the directory and backups if status says `interrupted`.

The [implementation report](../reports/guided-integration-2026-11-14.md) records
native and F401 evidence, failed runs, UI reference limitations and remaining work.

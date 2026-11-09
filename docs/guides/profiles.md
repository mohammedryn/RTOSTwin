# Resource-profile implementation

The CMake `RTOSTWIN_PROFILE` setting selects `minimal` (the default), `disabled`,
 `trace`, or `health`. The CLI uses the corresponding `[build] profile` setting. Flight remains unavailable.
Minimal has exactly 16 event slots and two 128-byte buffers, accepts application
category mask 0 or 1, and has no worker, health, dictionary or panic storage.
Trace supports category bits 1, 2, 4, 8 and 16 (default mask 15), configurable record
and frame capacities, and `RTOSTWIN_OBJECT_CAPACITY` from 1 to 32 (default 32).
Direct source compilation uses `-DRTOSTWIN_PROFILE=2` for trace and the same
capacity/category defines in every translation unit. Installed headers reject
conflicting defines. The fingerprint includes profile and object capacity; the
default minimal fingerprint is unchanged.

Disabled selects stateless stubs, without a port or kernel dependency. A valid
`rtostwin_init` returns OK after configuration validation; `start` and `stop`
return OK as no-ops. Invalid configuration still returns INVALID,
CONFIG_MISMATCH or UNSUPPORTED as appropriate. Record, poll, ISR, identity,
object-map and global clock requests return UNSUPPORTED (a null clock-info
output is INVALID); poll counts and stats are zero, and tx completion is a no-op.
The caller-owned clock32 utility remains functional. Disabled rejects the
FreeRTOS adapter. It neither creates a task nor produces transport frames.

`RTOSTWIN_EVENT(id, arg0, arg1)` omits all arguments in the disabled profile or
when `RTOSTWIN_DISABLE_INSTRUMENTATION=1` is defined before inclusion. Direct
function-call arguments retain ordinary C/C++ evaluation. These selectors make no hardware claim.

Use the compile/link verifier after provisioning the pinned Arm compiler,
CMake and Ninja:

```text
python tools/verify_profiles.py --toolchain-bin <Arm-toolchain-bin>
```

It builds baseline, macro-disabled, disabled, configured trace and default minimal consumers for M0+ and M4,
including the required runtime-library code, then reads actual ELF load/runtime
sections and linker maps. Defaults enforce 6144 incremental flash bytes and 1024
static/retained RAM bytes for this synthetic fixture; the two limits are explicit
command-line options. Source hashes and compiler identity accompany each report.
The macro-disabled case must retain zero SDK code/storage/symbols; disabled direct calls retain no SDK storage or port dependencies. Generated
images/maps/report remain under `build/profile verification/`.

The fixture is a compile/link model with a constant timestamp and synchronous
dummy uplink. It has no device startup/vector table and is never flashed. The
report leaves runtime caller stack, allocation interposition, RTOS storage,
physical backend cost, CPU and interrupt timing unmeasured. Compiler stack-usage
files can guide optimization but cannot replace measured stack high-water marks.
The JSON report includes available per-function compiler frames for linked
symbols; those exclude called functions and interrupt/context frames, and are
never relabeled as measured total caller stack.
The [release workload](../superpowers/specs/2026-11-08-portable-sdk-prd-design.md)
still requires real 60-second captures and the declared hardware/stack budgets.

The `health` profile selects category bit 16 by default and allows the same
explicit 1..32 object capacity and frame/record capacities as trace. Trace may
also select health bit 16. The optional static worker can be explicitly enabled
for either profile with the FreeRTOS adapter; no worker is created automatically.
Minimal and disabled continue to compile out health storage. Flight now retains triggered windows in the same ring; see [flight capture](flight-recording.md). See [health sampling](polling.md#opt-in-health-sampling) and the
[FreeRTOS provider](freertos-integration.md#health-provider-and-static-stack-ranges).

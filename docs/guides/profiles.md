# Resource-profile implementation

The current default core is the minimal application recorder: 16 logical event
slots and two 128-byte transfer buffers, with no required task, health sampler,
task dictionary or panic storage. Capacities are compile-time settings; changing
them changes the configuration fingerprint and the linked resource cost.

`RTOSTWIN_EVENT(id, arg0, arg1)` is the instrumentation macro. Define
`RTOSTWIN_DISABLE_INSTRUMENTATION=1` before including the SDK header to omit it
in a translation unit. None of its three arguments evaluate, including side
effects. Direct calls to `rtostwin_record` retain ordinary C/C++ argument
evaluation. A module can omit instrumentation while other modules keep the SDK
active. The complete disabled-profile build selector is subsequent work.

The health, trace and flight profile bundles, optional worker and their complete
CLI selectors remain in progress. Their features must be implemented and verified
before a successful build advertises them. See [progress](../reports/portable-sdk-progress.md).

Use the compile/link verifier after provisioning the pinned Arm compiler,
CMake and Ninja:

```text
python tools/verify_profiles.py --toolchain-bin <Arm-toolchain-bin>
```

It builds baseline, macro-disabled and default minimal consumers for M0+ and M4,
including the required runtime-library code, then reads actual ELF load/runtime
sections and linker maps. Defaults enforce 6144 incremental flash bytes and 1024
static/retained RAM bytes for this synthetic fixture; the two limits are explicit
command-line options. Source hashes and compiler identity accompany each report.
The macro-disabled case must retain zero SDK code/storage/symbols. Generated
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

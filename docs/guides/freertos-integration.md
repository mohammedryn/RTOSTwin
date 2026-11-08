# FreeRTOS integration

The optional `RTOSTwin::freertos` adapter is compiled against the application's
actual FreeRTOS headers, port and configuration. The initial reviewed reference
is **V11.1.0**, single-core, with `configUSE_TRACE_FACILITY=1`. Other versions,
disabled trace facility or SMP fail with an explicit compile diagnostic.
This narrow declaration is expanded only after testing additional combinations.
Public SDK/adapter headers expose no kernel or vendor types.

Build the core normally. To enable the adapter, set
`RTOSTWIN_BUILD_FREERTOS_ADAPTER=ON` and provision `FREERTOS_KERNEL_PATH`,
`FREERTOS_PORT_DIR` and `FREERTOS_CONFIG_DIR`. CMake does not fetch dependencies.
Initialize the application-owned clock/transport, call SDK init, announce the
actual clock frequency, then call `rtostwin_freertos_attach` before starting
recording. Attach currently validates kernel configuration and SDK lifecycle;
scheduler/resource recording hooks are introduced by the event task A4-3.
It does not claim event coverage merely because attachment returned OK.

The SDK defines neither `vApplicationIdleHook` nor
`vApplicationStackOverflowHook`. Existing application implementations retain those
names and behavior. Native link tests include both application hooks to guard
against accidental takeover. When optional SDK health/worker/event hooks are
selected, explicitly call or compose the relevant SDK hook in the application's
existing hook and preserve the application's handling order. Never define a
second application hook with the same symbol or silently replace a trace macro.

The portable core needs no kernel task or allocation. Reference applications may
have their own statically allocated tasks. Legacy v1 is a separate integration:
its runtime sampling flags and dynamically created telemetry task remain visible
in the legacy guide and allocation report. Do not link both lifecycle ABIs.

Reference dependency: [FreeRTOS-Kernel V11.1.0](https://github.com/FreeRTOS/FreeRTOS-Kernel/tree/V11.1.0),
peeled commit `dbf70559b27d39c1fdb68dfb9a32140b6a6777a0`, MIT license.
Native fake-header tests exercise diagnostics/lifecycle only; real reference
header and firmware builds are recorded separately in the progress report.

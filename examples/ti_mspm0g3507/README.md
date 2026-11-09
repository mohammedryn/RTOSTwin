# MSPM0G3507 reference firmware

Status: ELF/BIN/map link verified with GCC13.3.1 and FreeRTOS11.1.0; board execution
pending. This image exercises lifecycle, static application/kernel tasks, a
no-DWT timer clock and application event0x8000. The existing task records each
iteration and calls bounded poll(4) every second iteration; it delays one tick
at the configured1kHz tick. Spacing is nominal, not a measured workload or deadline.
No additional telemetry task is created. Physical transport is not yet selected: `tx_start` returns
`UNSUPPORTED` and never acknowledges nonexistent ownership. A6 completes the
physical path; this build is not a UART/RTT/SPI capture result.

The application keeps working after UNSUPPORTED, BUSY or a full recorder. The
debugger-visible rtostwin_example_record_status, rtostwin_example_poll_result and
SDK statistics show those refusals and eventual drops. Event arguments carry the
iteration counter and nominal service spacing in ticks. This deliberately makes
the missing physical backend visible instead of claiming successful transmission.

Provision [the pinned dependencies](../../dependencies.lock.json) using
[the guide](../../docs/guides/dependencies.md), then substitute absolute paths:

```text
cmake -S examples/ti_mspm0g3507 -B build/ti_mspm0g3507 -G Ninja -DCMAKE_BUILD_TYPE=MinSizeRel "-DCMAKE_TOOLCHAIN_FILE=<repo>/cmake/toolchains/arm-none-eabi.cmake" "-DRTOSTWIN_TOOLCHAIN_BIN=<tools>/bin" -DRTOSTWIN_CPU=cortex-m0plus -DRTOSTWIN_FLOAT_ABI=soft "-DFREERTOS_KERNEL_PATH=<deps>/FreeRTOS-Kernel" "-DCMSIS_ROOT=<deps>/CMSIS_5" "-DMSPM0_SDK_ROOT=<deps>/mspm0-sdk"
cmake --build build/ti_mspm0g3507
```

No CCS IDE, SysConfig installation or hidden local project is needed. Startup
and DriverLib are read from the pinned public TI source; board configuration and
linker script belong to this application. FreeRTOS includes both CM0 `port.c`
and `portasm.c`, with MPU explicitly disabled. TI DriverLib is a separate
unchanged dependency target; strict project warnings apply to owned code. A
GCC maybe-uninitialized diagnostic in an unused TI capture-mode function was
encountered when applying project-wide `-Werror` to the vendor library. That
function is discarded from this image; no upstream source was patched.

Fresh-reset LP-MSPM0G3507 is assumed, SYSOSC32MHz, PA0 LED, TIMG12 exclusive to
the example. TIMG12 is the32bit timer; BUSCLK/8 yields4MHz timestamps. It has no
prescaler, so the configured prescale field is zero. The application services
the extension each tick using a separate64bit millisecond guard and a one-second
bound. Sleep/tickless operation is disabled. The guard assumes tick servicing;
arbitrary prolonged global masking, debugger stops and clock changes require
explicit recovery/epoch handling and hardware validation. No DWT is selected.

Flash origin0 and SRAM0x20200000/32KiB follow the device memory map. This linker
does not emit BCR/BSL security-configuration regions. A2048byte main-stack
allowance is reserved; actual stack use is unmeasured. Build/link success is not
permission to flash a connected board, proof of reset retention or a footprint
budget result. Preserve TI BSD3Clause and bundled upstream notices if distributing
the linked firmware.

References: [TI device data sheet](https://www.ti.com/lit/gpn/mspm0g3507),
[pinned SDK](https://github.com/TexasInstruments/mspm0-sdk/tree/mspm0_sdk_2_05_00_05),
and [clock/port contract](../../docs/architecture/ports.md).

# MSPM0G3507 SPI capture peer

This is the bare-metal board binding for the bounded [SPI receiver core](../README.md).
It targets the TI MSPM0G3507 LaunchPad with MSPM0 SDK 2.05.00.05 and CMSIS 5.9.0.
It uses SPI1 in mode 0, an edge IRQ on a duplicate CS monitor wire, READY/DONE/ACCEPT
GPIOs, and UART0 TX for the raw-frame export. It does not start an RTOS, allocate
from a heap, take over SysTick, or alter the controller firmware's scheduling.

## Build

Provision the pinned ARM GNU toolchain, CMSIS, and MSPM0 SDK through the repository's
portable SDK environment, then configure this directory with
`cmake/toolchains/arm-none-eabi.cmake`, `RTOSTWIN_CPU=cortex-m0plus`, and
`RTOSTWIN_FLOAT_ABI=soft`. Build the `firmware` target. The output is
`firmware.elf` plus a raw `firmware.bin`; the linker reserves the same 2 KiB main
stack as the other MSPM0 reference image. Example commands from the repository root:

```powershell
. ./.superpowers/portable-sdk-execution/environment.ps1
$env:ARM_GCC_BIN = Split-Path -Parent $env:ARM_NONE_EABI_GCC
$env:CMSIS_ROOT = 'D:/rtostwin-tools/CMSIS_5-5.9.0'
$env:MSPM0_SDK_ROOT = 'D:/rtostwin-tools/mspm0-sdk-2.05.00.05'
cmake -S examples/spi_receiver/ti_mspm0g3507 -B build/mspm0-spi-peer -G Ninja `
  "-DCMAKE_TOOLCHAIN_FILE=$PWD/cmake/toolchains/arm-none-eabi.cmake" `
  -DRTOSTWIN_CPU=cortex-m0plus -DRTOSTWIN_FLOAT_ABI=soft `
  "-DRTOSTWIN_TOOLCHAIN_BIN=$env:ARM_GCC_BIN" `
  "-DCMSIS_ROOT=$env:CMSIS_ROOT" "-DMSPM0_SDK_ROOT=$env:MSPM0_SDK_ROOT"
cmake --build build/mspm0-spi-peer --target firmware
```

The project checks the pinned SDK revisions. It compiles the real TI driverlib,
startup vector table, receiver core, and CRC implementation. A successful link is
software build evidence only; it does not verify a board or wire.

For the READY/full-peer hardware case, build a separate test image with
`-DRTOSTWIN_MSPM0_PEER_TEST_PAUSE_EXPORT=ON`. It intentionally holds accepted raw
frames in the two-slot peer FIFO, so two valid transfers lower READY and a later
controller submission must return BUSY without another CS pulse. Inspect
`receiver.count`, `receiver.accepted`, and the handshake pins with a debugger or
logic analyzer. This image does not export frames; reset/reflash the normal build
before testing host capture or recovery. Never use the test image as a capture
peer.

## Nucleo-F401RE wiring

Power both boards from their own USB connections. Join grounds and use 3.3 V logic.
Do not connect either board's 5 V rail. Keep jumpers J21 in the LaunchPad's default
XDS UART backchannel position.

| Nucleo-F401RE SPI reference | MSPM0G3507 LaunchPad | Purpose |
|---|---|---|
| PB12 / SPI2 CS | PB6 / SPI1 CS0 **and** PB5 / GPIO input (PB5 on J27) | Peripheral select and separate edge monitor |
| PB13 / SPI2 SCK | PB9 / SPI1 SCLK | Controller clock |
| PB15 / SPI2 MOSI | PB8 / SPI1 PICO | Raw link bytes into the peer |
| PC0 | PB0 on the main LaunchPad headers | READY |
| PC1 | PB1 on the main LaunchPad headers | DONE |
| PC2 | PB4 on the main LaunchPad headers | ACCEPT |
| GND | GND | Common reference |
| — | UART0 TX / PA10 through XDS USB CDC | Host export, 460800 baud, 8N1 |

Leave Nucleo PB14 / MISO unconnected. The peer does not pin-mux or wire POCI. The
same Nucleo PB12 signal must reach both LaunchPad PB6 and PB5; PB5 on the lower
extension header J27 lets firmware observe CS edges without relying on peripheral
pin-mux input behavior. Use short wires and verify the LaunchPad connector pin
labels against the board silkscreen/schematic.

The reference uses a 32 MHz MSPM0 system clock. The Nucleo controller's APB1 clock
is 42 MHz and SPI2's selected `/256` divider yields 164062.5 Hz. This is a divider
calculation, not a measured bus rate. The peer exports each accepted raw SDK frame
unchanged through the LaunchPad XDS virtual COM port. Select that COM device at
460800 baud, 8 data bits, no parity, one stop bit; do not merge terminal text into
the binary capture.

## Bounded behavior and current proof

SPI RX and UART TX handlers each do at most four FIFO operations per entry. The
main loop drains an ended SPI transaction only after the peripheral is idle and
the RX FIFO is empty, then runs `WFI` when no finalization work is pending. READY
goes high only while an entire receiver slot is free. ACCEPT is set before DONE;
both remain stable until the next CS falling edge. The two-slot core releases a
span only after all of its bytes have been copied into the UART peripheral FIFO.
That proves the peer stopped reading the slot; it does not prove the PC received
or persisted those bytes.

The implementation leaves CS data-alignment/CSCLR disabled and keeps POCI
unrouted. TI's current [MSPM0G350x Errata, Rev. H](https://www.ti.com/lit/er/slaz742h/slaz742h.pdf)
describes a CSCLR-related mode-0 data shift (SPI_ERR_03) and an IDLE/BUSY status
toggle in peripheral receive-only mode (SPI_ERR_04). This firmware does not enable
CSCLR, keeps the driver's normal bidirectional datapath, and uses the independent
GPIO CS edge plus RX FIFO state for transaction boundaries. The idle indication is
only a wake-up hint, not an acceptance boundary. Physical checks must still cover
unintended SCK edges around CS, first-bit alignment, and clean signal levels.

The [hardware gate](../../../tests/hardware/spi_capture/README.md) records required
normal/back-to-back captures, full-peer behavior, malformed/truncated CS,
cancellation, reset/reconnect, exact raw export comparison and logic-analyzer
traces. No physical capture has been performed by this build.

Board routing reference: [TI LP-MSPM0G3507 LaunchPad User's Guide, Rev. E](https://www.ti.com/lit/ug/slau873e/slau873e.pdf),
especially the jumper map, connector pinout and schematics. J21 routes UART0 TX
(PA10) to the XDS backchannel in its default position.

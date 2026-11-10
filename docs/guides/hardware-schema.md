# Hardware definition schema 1

The optional hardware extension consists of three versioned tables supplied
together: `target`, `recorder` and `hardware`. Existing configurations that omit
all three retain their original normalized shape and archive ABI identity.
`build` still selects CPU/float ABI/profile; `sdk` still controls recorder storage
and compiled features. Hardware pin choices affect the full configuration digest,
not the portable core's ABI fingerprint.

The editor schemas are [rtostwin.schema.json](../../hardware/schema/rtostwin.schema.json)
and [profile.schema.json](../../hardware/schema/profile.schema.json). They describe
the structural shape of TOML converted to JSON. The runtime additionally checks
C identifiers, clock arithmetic, cited device constraints and declared ownership.
Schema validation alone does not establish a usable physical port.

```toml
[target]
version = 1
profile = "stm32f401re"
profile_version = 1
device = "STM32F401RE"
package = "LQFP64"

[recorder]
version = 1
frequency_hz = 84000000
resolution_ticks = 1
runs_in_sleep = false
guard_frequency_hz = 1000
max_guard_gap = 1000

[hardware]
version = 1
mode = "application"
reservations = []
grants = []

[hardware.callbacks]
lock = "app_lock"
unlock = "app_unlock"

[hardware.clock]
kind = "dwt"
backend_version = 1

[hardware.clock.dwt]
input_hz = 84000000
guard_callback = "app_guard"

[hardware.transport]
kind = "stm32f4_uart_dma"
backend_version = 1

[hardware.transport.stm32f4_uart_dma]
instance = "USART2"
tx_pin = "PA2"
tx_function = "USART2_TX"
alternate_function = 7
input_hz = 42000000
baud = 921600
word_bits = 8
parity = "none"
stop_bits = 1
dma_controller = "DMA1"
dma_stream = 6
dma_channel = 4
dma_memory = "SRAM"
irq_priority = 6
```

`application` is the default ownership mode. Application code initializes the
selected peripheral and provides the named saved-state lock/unlock functions.
Initialization, IRQ forwarding, guard sampling and transport service remain
explicit integration obligations. Selection never takes over system clocks,
SysTick, startup vectors or another driver's callbacks.

## Clock contract

`frequency_hz` describes timestamp ticks per second; `resolution_ticks` is their
resolution. DWT and the reviewed 32-bit timer extension require resolution 1.
The guard callback returns an independent, monotonic 64-bit count at
`guard_frequency_hz`; `max_guard_gap` uses those guard units. Its declared maximum
must be shorter than one raw-counter wrap. The application must actually service
the clock within that interval, including idle and transport backpressure.
An assertion in TOML does not verify that the guard runs or clocks remain stable.
Reset, frequency changes, ambiguous wraps and stopped clocks need the existing
clock-discontinuity integration.

Choose `clock.kind = "application"` with an `application.time_callback` for a
caller-provided 64-bit timestamp. Choose `timer32` with a matching `timer32` table
containing `instance`, `input_hz`, `divider`, `prescaler`, `width = 32`,
`counter_callback` and `guard_callback`. The asserted counter frequency must equal
`input_hz / divider / (prescaler + 1)` without fractional truncation. Other backend
tables must be removed when switching selection; stale namespaces are errors.

## Narrow device coverage

| Profile | Clock capability | Selected physical transport |
| --- | --- | --- |
| `stm32f401re` version 1, STM32F401RE/LQFP64 | DWT, asserted input at most 84 MHz, runtime availability still checked | USART2 TX on PA2/AF7, DMA1 stream 6/channel 4, SRAM, dedicated TX, 8N1, oversampling 16 |
| `ti_mspm0g3507` version 1, MSPM0G3507/LQFP64 | TIMG12, 32-bit, divider 8/prescaler 0, asserted input at most 80 MHz | None; use an application transport binding |
| `custom` version 1 | Application clock callback | Application TX or application uplink callbacks; pins/DMA/peripherals unvalidated |

These are reviewed subsets, not universal pin/DMA catalogs. An alternative valid
silicon route can still be outside the selected backend. The F401 backend has a
specific [DMA ownership contract](uart-dma.md). The TI reference's PA0 LED is not
a telemetry pin, and its current board TX remains unsupported until the
application supplies a real transport. SPI's portable controller/peer code does
not yet supply a reviewed board-generation profile, so schema 1 does not guess
SPI pins or create an apparently functional backend from its name.

Each profile contains source revisions, sections, URLs, upstream licenses and
pinned device-header hashes. The STM32 facts come from [DS10086 Rev 5](https://www.st.com/resource/en/datasheet/stm32f401re.pdf)
Figure 12/Table 9 and [RM0368 Rev 6](https://www.st.com/resource/en/reference_manual/rm0368-stm32f401xb-c-d-e-mb-reference-manual-stmicroelectronics.pdf)
Table 28. TI's [MSPM0G350x Rev C datasheet](https://www.ti.com/lit/ds/symlink/mspm0g3507.pdf)
timer-instance table identifies TIMG12 as 32-bit. Configuration rates and sleep
behavior remain application assertions until measured/read back on the board.
No vendor source or datasheet text is copied into generated firmware.

## Resources and validation coverage

The model derives resource claims only from selected, reviewed capabilities.
For F401 UART TX these include `pin:PA2`, `uart:USART2`,
`dma:DMA1:stream6`, `irq:USART2` and `irq:DMA1_Stream6`; DWT adds `clock:DWT`.
The TIMG12 binding claims `timer:TIMG12`. Application callback bindings infer no
physical peripheral claims. Custom profiles may keep an unreviewed device/package
label for documentation while reporting unavailable hardware validation.

`hardware.reservations` lists declared existing uses, with `id`, `owner`,
`access = "exclusive"` or `"shared"`, and an `arbiter` description for shared uses.
Duplicate or malformed reservations fail. A dedicated backend conflicts with
another owner's reservation, including a proposed shared UART: the UART backend
has no implemented arbiter merely because a string names one. An existing
application connection can instead use the explicit application/uplink contract.
Configuration cannot discover uses that were never declared.

Owned mode additionally requires every derived resource in `hardware.grants`.
Unrelated grants, system-clock/SysTick/vector ownership and owned custom targets
are rejected. Grants declare permission; initialization is available only when
a reviewed generation template implements it. Validation of a grant does not
mean that a generator or peripheral has run.

Coverage entries distinguish `proven` static consistency against a cited narrow
profile, `user_asserted` configuration/clock statements, and `unavailable` live
readback, wiring, undeclared uses and physical timing. None of these substitutes
for board validation, port conformance or the release budget measurements.

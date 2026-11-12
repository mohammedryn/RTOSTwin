# SPI capture peer

This directory contains the bounded receiver/export core for the version1
[SPI link](../../docs/protocol/spi-link.md). It has two static raw-frame slots,
incremental CRC validation, CS transaction accounting and token-checked immutable
export spans. The [MSPM0G3507 LaunchPad binding](ti_mspm0g3507/README.md) is a
complete bare-metal board example. It is a reference capture peer, not an SDK SPI
target port or a claim that every target-mode MCU is supported. Physical capture
remains pending.

The board serializes all core calls between IRQs and its exporter. At startup,
initialize only after every SPI/export reader is quiescent. `ready()` reports
capacity; drive physical READY high only after the target peripheral is armed for
the reserved slot. No other producer may consume that reservation. On CS falling,
call `begin()` and lower READY/DONE before the controller starts SCK. Supply each
received byte in order to `byte()`. On CS rising, call `end()`, publish ACCEPT,
then raise DONE. Preserve DONE/ACCEPT until the next CS. Board drivers must detect
overrun/CS abort correctly and must not feed late DMA data after ending a transaction.

The default maximum frame is128bytes; set `RTOSTWIN_SPI_CAPTURE_BYTES` consistently
for all receiver sources, and match the controller configuration. Each byte takes
fixed work (at most eight CRC bit steps); finishing a transaction never scans or
copies a frame. A malformed/full/truncated transaction publishes no partial data.
Counters saturate; aborted is the subset of rejected transactions ending before
their declared length. Peer acceptance means volatile FIFO commit.

An exporter calls `peek()` to own one complete raw span, sends only its bytes on a
binary channel, then calls `complete(token, true)` after a full independent copy or
confirmed reader completion. On failure, quiesce every reader before completing
false: the slot is retained for retry and export_failed increments. A partial
output prefix may already exist; preserve it and report the failure. Never mix
diagnostics into the raw stream. Tokens reject stale/duplicate completion and
stop before wrap; a reset/init must not be used to escape live ownership.

Compile `receiver.c` and `sdk/ports/spi/wire.c` with the SDK public include path.
No SDK recorder/kernel or heap is required by the peer core. The board example
adds real pinned TI driverlib and startup sources while retaining a no-RTOS,
no-heap event loop. Run
`ctest --preset host-debug -R spi --output-on-failure` after building to exercise
CRC, truncation at every byte, overlength/extra/corrupt frames, FIFO saturation,
export failures, exact bytes, simultaneous receive/export and token exhaustion.
These are software tests; no target hardware has executed this core yet.

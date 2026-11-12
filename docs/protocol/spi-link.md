# SPI capture link, version 1

This freezes the link contract for A6-3 implementation. Implementation and physical
capture status are tracked in [progress](../reports/portable-sdk-progress.md).
The SDK MCU is the SPI controller; a dedicated capture peer is the SPI target.
This does not add SDK target-mode support. Application drivers own pins, clocks,
DMA and vectors. No universal pin mapping follows from a Cortex-M core name.

Use mode0, MSB first, dedicated active-low CS and one complete transaction per CS
assertion. The Nucleo-F401RE/MSPM0G3507 software reference selects the STM32F401
SPI2 `/256` divider from a 42 MHz APB1 clock, for a calculated 164062.5 Hz SCK. This
rate is register-derived and has not been measured on hardware. It is a
board-specific example, not a universal speed guarantee. See the
[peer board guide](../../examples/spi_receiver/ti_mspm0g3507/README.md).
Bytes are:

| Field | Bytes | Meaning |
|---|---:|---|
| Length | 2 | Little-endian raw-frame length L,1..configured peer capacity |
| Frame | L | Unchanged complete SDK frame, opaque to the link |
| Link CRC | 2 | Little-endian CRC16-CCITT-FALSE over the length and frame |

CRC parameters: polynomial0x1021, initial0xffff, no reflection, xorout0;
`123456789` gives0x29b1. CS remains asserted across all segments. Exactly L+4
bytes are required. Oversized, truncated, extra-byte, bad-CRC and aborted
transactions never publish partial frames. The host validates the inner protocol;
link acceptance alone does not certify valid telemetry. No link bytes appear in
the exported host stream.

Three peer-to-controller signals make reservation and acceptance observable:

| Signal | Contract |
|---|---|
| READY | A whole maximum-size receive slot is reserved and receiver armed |
| DONE | The last CS transaction has been validated and its result is stable |
| ACCEPT | While DONE is high:1 means committed to the peer FIFO;0 means rejected |

Low is the reset/disconnected-safe default, enforced by the reviewed electrical
design. READY reserves space until CS assertion or an explicit peer reset. It
cannot be withdrawn simply because the exporter becomes busy. A full FIFO drives
READY low before any new acceptance. Controller submission with READY low returns
BUSY, performs no CS/DMA operation and retains the exact SDK frame for retry.

After seeing READY high the controller may accept ownership and assert CS. The
peer lowers READY and DONE, consuming the reservation. Before clocking bytes the
controller must observe both low, so a previous DONE cannot acknowledge a new
transaction. It starts the asynchronous driver only after this handshake. The
driver must preserve the header/frame/trailer spans until it confirms that DMA
and the SPI shifter have stopped reading/clocking them.

After successful controller shift completion, CS rises. The peer checks the
complete transaction, commits the raw frame or rejects it, sets ACCEPT, then
raises DONE. ACCEPT remains stable while DONE is high, until the next CS assertion.
READY may rise independently when a new slot is reserved; FIFO saturation must
not hide DONE. The controller completes the SDK transfer only after observing the
fresh DONE result. Peer acceptance means queued in volatile peer memory, not
durable host delivery.

Every handshake has a configured finite deadline from an application-owned
monotonic clock. Service calls never spin or wait. A timeout after acceptance is
an observable transport failure. If a driver still owns any source segment,
failure completion waits for confirmed cancellation/quiescence; a timeout cannot
grant source reuse. A permanently stuck reader can retain ownership indefinitely.
Partial bytes or a lost result create an unknown delivery outcome: record failure
and do not automatically resend an accepted frame, which could duplicate it.

The application driver's local nonzero attempt token must fence late/duplicate
completion against later transfers. It is an ownership guard, not a wire sequence
or security mechanism. A peer reset invalidates an ongoing handshake. It does not
retroactively prove that already committed frames reached the host.

The receiver uses a fixed bounded FIFO and reserves before READY. It exports only
concatenated complete raw frames, using a nonblocking binary channel. A frame
remains immutable while an exporter owns it; partial output or failure cannot
free/reuse it while a reader remains. Counters distinguish accepted, rejected,
CS-aborted, exported and export-failed frames. No console text shares the binary
stream. Matching controller/peer maximum-frame configuration, firmware IDs,
resources and electrical setup must be recorded together.

The physical gate must cover normal capture, full peer, malformed/truncated CS,
SPI peripheral overrun, delayed cancellation, reset/reconnect and lost result.
Retain raw exports, peer counters, controller loss counters and logic traces.
SPI shift completion alone is not peer acceptance or host-delivery evidence. The
board binding now records exact reference pins and configured clocks. Physical
confirmation of the wires, levels, clock, timing, host capture, cancellation and
full-peer behavior remains pending.

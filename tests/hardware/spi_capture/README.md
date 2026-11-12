# SPI capture physical gate — pending

The F401 controller and MSPM0G3507 peer cross-compile and link, and the host
fixtures exercise framing, backpressure, cancellation, malformed input and raw
export. No two-board capture or logic-analyzer run has been made. This procedure
is the remaining physical acceptance gate; it is not a report of completed tests.

## Record before each run

- NUCLEO-F401RE and LP-MSPM0G3507 board revisions and serial numbers.
- Exact `firmware.elf`, `.bin`, map, build ID, compiler, SDK and CMSIS versions for
  both boards. Preserve SHA-256 hashes with the capture.
- F401 PLL/APB1 rates and calculated SPI2 SCK. The current build selects APB1
  42 MHz divided by 256 (164062.5 Hz by calculation); record the measured value
  from the logic analyzer separately.
- Confirm SPI mode 0, MSB-first, duplicate active-low CS to PB6 and PB5, the three
  handshake wires, common ground, 3.3 V levels and unused MISO. Keep the LaunchPad
  J21 UART0_TX-to-XDS shunt installed.
- Host COM port, host software version and capture directory. Use a new output
  directory for every run.

## Capture and exercise

1. Flash the normal peer build and the F401 reference build configured with
   `-DRTOSTWIN_REFERENCE_TRANSPORT=SPI`. Start binary capture from the LaunchPad's
   XDS virtual COM port at 460800 baud, 8N1:

   ```text
   rtostwin capture --port <peer-com-port> --baud 460800 --duration 60 --output captures/spi-normal-001
   ```

2. Generate repeated telemetry frames, including maximum configured frame size
   and back-to-back transfers. Preserve `raw.bin`, `capture.json`, and
   `errors.jsonl`. Decode the captured stream and compare the frame bytes and
   host-observed events with the controller and peer counters.
3. For the full-peer case, build/flash the separate peer image with
   `RTOSTWIN_MSPM0_PEER_TEST_PAUSE_EXPORT=ON`. After two accepted frames, confirm
   `receiver.count == 2`, READY is low, and a later controller submission returns
   BUSY without a CS pulse. This test image deliberately does not export frames;
   reset/reflash the normal image before checking capture recovery. In a normal
   capture, export frees capacity only after the full raw span has been copied
   into the UART FIFO.
4. Exercise malformed length, truncated frame, extra byte, bad CRC, SPI RX overrun,
   short CS pulse, controller timeout/cancel, peer reset, host disconnect/reconnect
   and resumed capture. Preserve rejected raw bytes where available; no rejected
   or partial transaction may appear as an accepted frame.
5. Use a logic analyzer on CS, SCK, MOSI, READY, DONE and ACCEPT. Check the mode-0
   first bit, byte alignment across CS, no SCK glitches around CS edges, and the
   ordering `ACCEPT` before `DONE`. Verify measured clock and handshake timing.
6. Record known limits and missed/ambiguous delivery separately. UART FIFO copy,
   SPI shift completion and peer ACCEPT do not independently prove that the host
   persisted a frame.

The peer is built with CSCLR disabled. TI's current
[MSPM0G350x Errata, Rev. H](https://www.ti.com/lit/er/slaz742h/slaz742h.pdf)
describes SPI_ERR_03 and SPI_ERR_04; check the current revision before hardware
work. The LaunchPad jumper/pin reference is the
[LP-MSPM0G3507 User's Guide, Rev. E](https://www.ti.com/lit/ug/slau873e/slau873e.pdf).

Do not mark this gate passed until raw captures, receiver/counter state, firmware
identities and analyzer traces are saved together and independently reviewed.

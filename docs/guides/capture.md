# Capture raw telemetry

The CLI reads serial, regular files or redirected binary stdin. It creates a new
directory containing raw.bin, capture.json and errors.jsonl. Existing output is
refused before opening the source. Partial captures remain available after a
disconnect or interruption.

File and stdin capture use the Python standard library. Serial capture uses the
pinned optional dependency:

```text
python -m pip install ".[capture]"
```

Create the parent captures directory first. Each output below must be new:

```text
rtostwin capture --port COM7 --baud 921600 --duration 60 --output captures/f401-001
rtostwin capture --file original.bin --output captures/replay-001
```

Serial defaults to 921600 baud, 8N1 and no flow control. DTR/RTS are set inactive
before open. An OS or driver can still pulse those lines when opening the port;
check the adapter's reset wiring. Read waits use a timeout of at most 50 ms,
shortened for the remaining capture duration. These settings follow the
[pySerial 3.5 API](https://pyserial.readthedocs.io/en/latest/pyserial_api.html).

For stdin on POSIX shells:

```sh
rtostwin capture --stdin --output captures/stdin-001 < original.bin
```

On Windows, use binary redirection through cmd rather than a text pipeline:

```text
cmd.exe /d /c "rtostwin capture --stdin --output captures\stdin-001 < original.bin"
```

Stdin accepts a redirected regular file or pipe. The caller retains its original
descriptor; capture closes its own duplicate. An idle pipe respects the duration
limit without leaving a reader thread behind. Windows uses
[GetFileType](https://learn.microsoft.com/windows/win32/api/fileapi/nf-fileapi-getfiletype)
and [PeekNamedPipe](https://learn.microsoft.com/windows/win32/api/namedpipeapi/nf-namedpipeapi-peeknamedpipe)
with a sole-reader contract. POSIX uses select. Interactive console input is
rejected.

Default limits are 10 seconds and 64 MiB of raw bytes, with reads of 4096 bytes
and a v2 decoder frame bound of 512 bytes. Use --duration, --max-bytes,
--chunk-bytes and --max-frame-bytes to change them. A configured frame larger
than 512 bytes needs the matching decoder bound. Chunks are limited to 65536 bytes. Duration is checked
between bounded source reads; filesystem I/O does not provide a hard real-time
deadline.

The default v2 pass records CRC, envelope, semantic and final truncation
diagnostics while saving every raw byte. errors.jsonl streams those observations
in order. Its read_bytes field is the cumulative input read at observation time;
it is a chunk-level position. For v1 or other opaque input, select --validation raw:

```text
rtostwin capture --file old-v1.bin --validation raw --output captures/legacy-001
```

capture.json records source settings, limits, exact byte count/hash, decoded
frame count, error counts and termination reason. completed means the requested
capture ended at EOF or its configured limit. Source errors and interruptions
set it false. validation_complete describes the v2 pass over the saved prefix;
frame and error counts describe its result. Raw mode leaves it false. A completed
pass alone does not establish restored session metadata or a healthy device.

Exit codes: 0 for completed capture or help, 1 for semantic, source or output
failure, 2 for command-line usage errors (such as missing, conflicting or
malformed arguments or an invalid choice), and 130 for interruption. Partial
files are retained where possible. If writing to the output filesystem fails,
capture.json may not exist; inspect the report if it was successfully written.
Source diagnostics are bounded; truncated messages are marked. CaptureSource API descriptions are
flat dictionaries with at most 16 scalar entries, keys up to 64 characters and
strings up to 2048 characters;
integer width and finite numeric values are validated before
serialization.

loop:// selects a local pySerial diagnostic source. Tests use it without MCU
hardware. Physical UART capture, DMA/error/cancel behavior, receiver reconnection,
RTT/probe and SPI peer gates remain open. Capturing does not configure or flash
firmware. Full decoding and diagnostic reports follow in A7.

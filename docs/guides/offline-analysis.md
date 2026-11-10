# Offline capture analysis

The CLI reads the frozen v2 protocol from a raw file or a capture directory.
It does not need a dashboard, network connection, serial dependency or GUI.

```powershell
rtostwin decode --input captures/run-1 --output decoded.json
rtostwin report --input captures/run-1 --output report.txt
rtostwin report --input captures/run-1 --elf application.elf --toolchain-bin C:/arm/bin
rtostwin perfetto --input captures/run-1 --output trace.json
```

Output paths must be new. A completed UTF-8 file is published with an exclusive
hard link; an existing file is never replaced. A filesystem without hard-link
support returns an error. Without `--output`, the command writes to stdout.
The input is read without modification. Usage errors return 2; read, limit and
output errors return 1; interruption returns 130. A successful decode returns 0
even when the captured stream contains reported corruption or incomplete data.
Inspect `diagnostics` and the report before interpreting it.

## Bounds and recovery

Defaults are 64 MiB input, 100,000 event records, 32 sessions, 64 distinct retained
panic bodies and 512 bytes per frame. All analysis commands accept
`--max-bytes`, `--max-events`, `--max-sessions`, `--max-panics` and
`--max-frame-bytes`. Exceeding a collection limit fails the command before any
output file is published. Frame parsing, metadata limits and atomic reassembly
use the production [decoder and recovery rules](../protocol/v2.md).

The result retains a SHA-256 of the bytes actually read, their count, raw event
ticks, IDs, arguments, validated panic bytes, raw supported register values,
session/build context and diagnostics. A bundle's `capture.json` hash is checked
when present. Unknown fields remain unknown. A lost map cannot authorize object
names. Application arguments are not treated as object IDs. CRC failures, frame
sequence discontinuities, record sequence discontinuities and cumulative device
LOSS counters remain separate observations; adding them would double count
evidence. Sequence discontinuity counts are counts of breaks, not missing bytes
or events. A partial transaction discarded at a context break remains visible.

Raw files do not retain frame arrival timestamps. Offline replay therefore uses
a deterministic clock and cannot check the live two-second transaction TTL.
The existing transaction count, size and chunk bounds still apply. This command
does not decode the separate compatibility v1 format or certify reset causes,
hardware timing, complete intervals or causal explanations.

## Application identity before symbol names

Only a validated PANIC body with a known 20-byte application firmware identity
can authorize fault symbol names. An SDK archive ID or configuration fingerprint
does not identify the application's linked code. If no ELF is supplied, the ID
is unknown, a tool is missing, or the ELF identity differs, the report keeps raw
PC/LR values and gives a symbol status. It never picks a nearby name by guess.

The optional tool is GNU `arm-none-eabi-readelf`, selected by `--toolchain-bin`,
the directory of `ARM_NONE_EABI_GCC`, or PATH. It runs through an argument array,
with bounded execution time and output. The ELF must be a linked little-endian
ELF32 Arm image, at most 64 MiB, with a unique matching GNU build ID. The tool
reads defined nonzero-size function ranges; Thumb address bit 0 is normalized,
and ambiguous overlapping ranges remain unresolved. Exact aliases are retained.
The ELF is hashed before and after inspection to detect a concurrent change.

A GNU build ID is an identifier, not a signature or a guarantee that the file has
not been patched. Supply the exact ELF from your trusted firmware build. See the
primary [GNU ld build-ID documentation](https://sourceware.org/binutils/docs/ld/Options.html)
and [GNU readelf documentation](https://sourceware.org/binutils/docs/binutils/readelf.html).

## Perfetto mapping

`perfetto` emits Chrome Trace Event JSON. Import that file in a separately chosen
Perfetto instance; the CLI does not open a browser or upload the capture.
Every observed event is a thread-scoped instant (`ph: "i"`). No task-duration
bars or Linux scheduler intervals are invented. Each session/epoch/frequency
domain starts at zero independently. Timestamp rollback starts another domain.
The JSON explicitly marks cross-domain alignment as unavailable, so simultaneous
zero positions in different tracks do not mean simultaneous physical events.

Positions round down to integer microseconds. Original 64-bit ticks are decimal
strings in event arguments, preserving their exact value in JavaScript readers.
Unknown clocks and positions outside exact JSON integer range are omitted with
separate counts. Their raw events remain in `decode` output. Frame and record
loss can leave gaps; instant observations do not claim continuous execution.

Perfetto's [other-format guide](https://perfetto.dev/docs/getting-started/other-formats)
and [FAQ](https://perfetto.dev/docs/faq) describe the Chrome JSON importer and its
best-effort support. This export uses basic instants and process metadata only.

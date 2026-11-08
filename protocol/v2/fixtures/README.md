# Independent wire vectors

`golden.json` contains literal complete frames, payload bytes and selected expected
semantic values for all seven frame types. PANIC is split across three frames.
The four-event frame is exactly 126 bytes and includes record-sequence wrap.
The corrupted vector changes only the final CRC byte.

These were authored before either production codec using field literals from
`docs/protocol/v2.md`, Python's `struct.pack` with explicit little-endian formats,
`binascii.crc_hqx(data, 0xffff)` and `zlib.crc32`. The standard CRC check strings
were checked first. Codec tests consume the stored bytes; they must not rewrite
expectations by calling the encoder under test.

`freeze.json` records SHA-256 digests of the revision-1 contract, vectors and the
unchanged v1 vectors/header/specification. v2 files use LF for repeatable checkout
digests. v1 historical bytes retain their existing exact-byte attributes.

The vectors define bytes, not evidence of a hardware capture. Full producer,
decoder, recovery and hardware gates are tracked separately in the SDK plan.

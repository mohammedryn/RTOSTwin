# Current v1 implementation notes

The [frozen v1 specification](v1.md) and header remain byte-preserved. This document records subsequent implementation corrections without rewriting historical proof.

## Emitter capacity

The v1 task delta tag has four task-index bits; high nibble `0xF` is reserved for system fields. Current emitters therefore accept at most 15 tasks. `RTOSTWIN_V1_MAX_TASKS` defaults to 15; values outside 1–15 fail compilation. A snapshot whose task count exceeds the configured capacity is rejected before task-array access or serialization. It is never silently truncated by the encoder.

Historical 16-task keyframes remain valid decoder inputs. Restricting a current emitter does not change historical framing or golden bytes. Stable identity and expanded capacity require the separately versioned protocol, not reinterpretation of v1 tags.

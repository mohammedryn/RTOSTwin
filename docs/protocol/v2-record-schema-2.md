# RTOSTwin v2 record schema 2

This versioned extension retains the v2 envelope and the 24-byte event layout
of [record schema 1](v2.md). Schema 2 includes every schema 1 event and adds:

| ID | Meaning | arg0 | arg1 |
|---|---|---|---|
| 0x1003 | task blocked | task object ID | generation |
| 0x1004 | task ready | task object ID | generation |

BLOCKED and READY report observed transitions, not inferred switch causes.
READY for an already running task is idempotent. A consumer must treat missing
or unobserved transitions and loss as unknown, and must not infer that a task
blocked merely because it was switched out.

BUILD record_schema and each EVENTS record_schema identify the supported event
catalog. Scheduler-enabled compiled configurations advertise schema 2; minimal
application-only configurations may advertise schema 1. A decoder must validate
EVENTS against its own catalog and the current BUILD schema. Schema 1 rejects the
new IDs, and schema 1-only readers reject schema 2. Schema 1 bytes and golden
vectors are unchanged. Neither extension changes metadata payload schema 1.

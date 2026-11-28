# RTOSTwin commit ledger

This file uses the requested filename `commit_legder.md`. It explains intent, implementation decisions, changes, validation and references; it records engineering rationale and trade-offs, not a claim of universal optimality.

Commits are local on `feat/portable-sdk`. Personal files are excluded. No push, publication, Ponytail, Co-Authored-By trailer or assistant credit is authorized. Missing hardware proof remains explicit. Commit hashes are filled by the following ledger update because a commit cannot contain its own hash.

## 01. chore(repo): stop tracking generated validation outputs

Commit: `9a679ae31f3f`

**Intent and problem:** Keep compiler products and interpreter caches out of source control while preserving the existing local files.

**What changed:** Remove 26 named .exe, .o and .pyc entries from tracking; introduce this requested commit ledger. No runtime source changes.

**Design rationale and trade-offs:** Generated products depend on host/tool versions and conceal source provenance. Untracking retains the user?s disk copies and makes repeat builds the source of executable truth. Unique review source is preserved separately in the migration.

**Validation:** P0 already passed 8 native suites and 15 Python tests; all 26 disk files were hash-verified unchanged; repository tracking check rerun after this commit.

**References:** [Approved cleanup](docs/superpowers/plans/2026-11-09-repository-cleanup.md); [inventory](evidence/portable-sdk/migration/inventory.json).

## 02. chore(evidence): preserve exact historical capture bytes

Commit: `2864106bd276`

**Intent and problem:** Make historical proof survive future checkouts without silently changing pure or mixed line endings.

**What changed:** Store exact original bytes for 157 named retained files and disable text conversion for frozen history/protocol/evidence. This is capture representation only, not new algorithms or new measurements.

**Design rationale and trade-offs:** The original working snapshot contains mixed endings that an LF Git blob plus CRLF checkout policy cannot reproduce. Raw storage and scoped attributes preserve the real evidence. The wide file count is one atomic data-preservation concern, not a bulk implementation change.

**Validation:** All 262 immutable hashes match the original snapshot; baseline-derived clean exports with autocrlf=false and true matched 262/262; original personal files remain untouched.

**References:** [Git attributes text conversion](https://git-scm.com/docs/gitattributes); [byte policy](evidence/portable-sdk/migration/checkout-byte-policy.json); [review](docs/reports/repository-cleanup-review-2026-11-09.md).

## 03. refactor(sdk): relocate v1 agent and native test targets

Commit: `8d7a6249efca`

**Intent and problem:** Give the existing MCU library, protocol contract and tests canonical SDK locations without changing their behavior.

**What changed:** Move the compatibility agent, public/default/test config, canonical v1 header, frozen specification and eight suites; use explicit include paths; add shared native source manifest and CMake/CTest wiring. Preserve the unimplemented ESP32 proposal as history.

**Design rationale and trade-offs:** A physical move removes hidden dependencies on a historical implementation root. Separating test/application/default configuration prevents include-order surprises. The same explicit manifest drives both runners; encoder/profiler white-box sources are compiled once. No portable API is claimed in this commit.

**Validation:** Eight existing native suites and CTest 8/8 passed; frozen header/spec hashes and 37 C token streams were verified before/after migration.

**References:** [Approved cleanup](docs/superpowers/plans/2026-11-09-repository-cleanup.md); [source manifest](tools/legacy_test_manifest.json); [protocol v1](docs/protocol/v1.md).

## 04. refactor(bridge): relocate host pipeline and scope test discovery

Commit: `101a0c7f31a9`

**Intent and problem:** Keep host metrics tooling separate from firmware and prevent archived code from contaminating active tests.

**What changed:** Move bridge modules/tests to host/bridge; resolve manual launcher scripts relative to the launcher; update mock help; constrain default pytest discovery.

**Design rationale and trade-offs:** Sibling module adjacency preserves imports with minimal churn. Native subprocess byte forwarding avoids shell transcoding. Explicit discovery fixes reproduced historical SyntaxError/import collisions without editing archive contents.

**Validation:** The original and relocated bridge suites passed 15/15; root pytest passed 15/15 after reproducing archive discovery errors.

**References:** [Compatibility quick start](docs/guides/legacy-quick-start.md); [pytest discovery configuration](pytest.ini); [P0 review](docs/reports/repository-cleanup-review-2026-11-09.md).

## 05. refactor(examples): separate legacy FreeRTOS application sketches

Commit: `d9580c0fdb6d`

**Intent and problem:** Separate application sketches from reusable library sources without presenting them as complete board projects.

**What changed:** Move blinky and sensor examples, replace relative library header paths with configured public includes, and describe missing board dependencies.

**Design rationale and trade-offs:** Examples consume the public API rather than reaching into an implementation tree. Keeping them explicitly legacy avoids false reproducible-firmware claims until complete board builds are supplied.

**Validation:** C token preservation verified both application sketches differ only in include references; native regression suites remain green.

**References:** [Firmware integration guide](docs/guides/embed_rtostwin_in_stm32.md); [portable SDK plan A2-3](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md).

## 06. refactor(metrics): consolidate the optional monitoring integration

Commit: `77f7edb25ae0`

**Intent and problem:** Keep optional deployment assets outside the MCU library and maintain one dashboard authority.

**What changed:** Move Compose/provisioning and the experimental metrics proposal; remove only the byte-identical redundant dashboard copy. Existing image versions, datasource UID, labels and queries remain.

**Design rationale and trade-offs:** The metrics stack is an integration, not a required SDK dependency. Keeping its relative mounts together avoids hidden current-directory assumptions and reduces dashboard drift.

**Validation:** Dashboard JSON, relative Compose mount paths and exact duplicate identity checked; live Docker config execution remains pending because Docker is unavailable.

**References:** [Metrics integration](integrations/metrics/README.md); [experimental proposal](docs/protocol/rtos_metrics.md); [migration map](docs/architecture/repository-migration.md).

## 07. docs(history): archive superseded requirements and ownership records

Commit: `da00004cf31b`

**Intent and problem:** Make current requirements unambiguous while retaining distinct historical decisions and contribution records.

**What changed:** Relocate both named PRD sets, prior metric draft, role checklists, earlier overview and audit log. Preserve original bytes rather than merging differing documents.

**Design rationale and trade-offs:** Names and historical requirements must not compete with the current portable SDK authority. Separate provenance is safer than content deduplication when documents differ.

**Validation:** Every source has a recorded destination and original SHA-256 match; no personal ignored notes are included.

**References:** [Migration inventory](evidence/portable-sdk/migration/inventory.json); [current PRD](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md).

## 08. docs(learning): separate tracked exercises from product source

Commit: `d39dabbdc7a3`

**Intent and problem:** Retain project learning material without allowing it into product builds or default test collection.

**What changed:** Move the 25 tracked learning files to docs/learning with their internal hierarchy preserved. Ignored original study notes remain untouched.

**Design rationale and trade-offs:** Explicit build/test source lists prevent similarly named exercises from being mistaken for the active encoder, CRC or runtime. Moving only tracked files avoids sweeping personal notes into source control.

**Validation:** Inventory coverage, original content preservation and explicit native/pytest discovery boundaries checked.

**References:** [Layout guide](docs/architecture/repository-layout.md); [native source manifest](tools/legacy_test_manifest.json).

## 09. docs(reports): preserve validation provenance in canonical locations

Commit: `5a38cbb1df47`

**Intent and problem:** Keep distinct hardware/review records and exact captured context while consolidating active report navigation.

**What changed:** Move VNV hardware/completion reports and historical entry documents; consolidate the identical PDF; retain original guide copies and unique review programs/headers/notes.

**Design rationale and trade-offs:** Reports describe a specific historical build. Separate provenance avoids implying that old measurements certify later packaging. Unique validation source is not treated as disposable build output.

**Validation:** Original report/archive hashes match; distinct Markdown reports and unique review sources survive; the consolidated PDF was byte-identical.

**References:** [Historical validation](docs/reports/hardware_validation_2026-05-10.md); [P0 review](docs/reports/repository-cleanup-review-2026-11-09.md).

## 10. docs(sdk): record cleanup gates and portable execution authority

Commit: `78759dbbd81b`

**Intent and problem:** Provide current integration/navigation and durable requirements so subsequent implementation is reviewable and reproducible.

**What changed:** Record the approved PRD/plan, migration map, original/final receipts, current guides and root navigation; preserve the focused-commit and ledger preference in project instructions.

**Design rationale and trade-offs:** Implementation is judged against explicit contracts and measured evidence with historical claims separated from current behavior. These detailed planning records change no runtime algorithms.

**Validation:** P0 native 8/8, Python 15/15, immutable 262-file checks, clean checkout simulations and independent review are recorded; hardware/Docker limits remain visible.

**References:** [PRD](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md); [plan](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md); [migration review](docs/reports/repository-cleanup-review-2026-11-09.md).

## 11. build(repo): run canonical host suites and repository contracts in CI

Commit: `f7839e46e1fa`

**Intent and problem:** Replace obsolete runtime paths and misleading compile checks with executable baseline automation.

**What changed:** Consolidate root CI; run explicit native/bridge suites on configured Windows/Linux jobs; add inventory/evidence/path checks; update audit paths and graph exclusions.

**Design rationale and trade-offs:** A check that never links intended sources is not a build gate. Allocation scans remain supplemental, and archived sources stay outside active extraction/builds. Existing ignore additions survive.

**Validation:** CMake/Ninja/CTest 8/8, Python 15/15, repository contracts and current source audit passed locally. Remote CI and Docker execution are not claimed.

**References:** [Dependencies](docs/guides/dependencies.md); [manifest](tools/legacy_test_manifest.json); [Actions checkout](https://github.com/actions/checkout); [Actions Python](https://github.com/actions/setup-python).

## 12. fix(v1): reject task counts reserved by system delta tags

Commit: `71e21f451ff4`

**Intent and problem:** Prevent a sixteenth task from being accepted by a delta-capable emitter when its task nibble collides with system tags.

**What changed:** Default the configured emitter limit to 15, reject invalid configured limits at compile time and reject oversized snapshots before encoding. Leave frozen protocol fixtures and historical 16-task reader compatibility intact.

**Design rationale and trade-offs:** Rejecting an unrepresentable configuration is safer than emitting a task that silently stops receiving deltas. The frozen v1 specification is retained and implementation notes are separate. A larger index requires a new protocol.

**Validation:** Both regressions failed before the fix: 16-task snapshot was encoded and invalid configuration compiled. After the fix: native suites 8/8, root pytest 16/16, repository checks and AST refresh passed.

**References:** [Frozen v1 delta tags](docs/protocol/v1.md); [PRD A1](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md); [current notes](docs/protocol/v1-implementation.md).

## 13. fix(encoder): commit delta history only after transport acceptance

Commit: `c24aa0903633`

**Intent and problem:** A refused frame must not make the next delta depend on state that the receiver never received.

**What changed:** Separate prepared candidate storage from committed encoder history; add one-shot acceptance commit; wire lifecycle submission to commit only on accepted transport. Empty/failed encodes invalidate the candidate token.

**Design rationale and trade-offs:** Preparing bytes is not delivery. A candidate snapshot preserves the exact proposed state until queue acceptance; one producer owns the encode-submit-commit transaction. Fixed extra storage is explicit and requires fresh footprint measurement. Host gap recovery still handles failures after acceptance.

**Validation:** An unaccepted-first-frame regression failed against old code. Retry, unchanged, duplicate-commit and too-small-buffer cases now pass; eight C suites and 16 Python tests passed; AST refreshed.

**References:** [PRD A1.3](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md); [v1 acceptance notes](docs/protocol/v1-implementation.md).

## 14. fix(transport): retain immutable bytes until transfer completion

Commit: `2c333da57226`

**Intent and problem:** Prevent DMA from observing a producer rewriting its source bytes.

**What changed:** Copy accepted frames into fixed transport-owned storage, retain ownership until completion/error, reject BUSY without mutation, and separate refused starts from accepted-transfer failures. Add a ninth native regression suite while requiring all eight original suites.

**Design rationale and trade-offs:** A fixed copy gives a clear single-producer ownership boundary without heap allocation. It costs 512 bytes plus control state and task-context copying; historical resource figures are not reused. Ownership is established before driver start so inline completion is safe. Reinitialization cannot revoke ownership. Driver completion forwarding is mandatory.

**Validation:** Caller mutation failed before the fix. BUSY, reinitialization, asynchronous error, duplicate completion, refused start and inline completion pass. Native/CTest 9/9, Python 16/16, repository checks and graph refresh passed.

**References:** [PRD transfer contract](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md); [ST HAL UART v1.8.3](https://github.com/STMicroelectronics/stm32f4xx-hal-driver/blob/v1.8.3/Src/stm32f4xx_hal_uart.c).

## 15. fix(uart): forward completion only after HAL releases transmit memory

Commit: `39de49253ebc`

**Intent and problem:** Close the real STM32 completion path without freeing a DMA span on an unrelated receive error.

**What changed:** Add application-forwarded completion/error functions, ignore other handles and active TX states, correct stale header declarations, document exclusive normal-DMA ownership and register a HAL-boundary test.

**Design rationale and trade-offs:** The application retains its HAL callbacks and initialization. A receive error is not proof that TX stopped; only READY or receive-only BUSY states release TX storage. Circular DMA remains unsupported. These checks retain memory conservatively rather than guessing cancellation completed.

**Validation:** The missing forwarding API first failed to link. Real adapter plus fake HAL now tests wrong handle, premature completion, RX error during TX, normal completion and confirmed failure. Native suites 10/10 and Python 16/16 passed; graph refreshed. Hardware remains pending.

**References:** [ST HAL UART v1.8.3](https://github.com/STMicroelectronics/stm32f4xx-hal-driver/blob/v1.8.3/Src/stm32f4xx_hal_uart.c), especially UART_DMAError and UART_EndTransmit_IT; [application integration](docs/guides/embed_rtostwin_in_stm32.md).

## 16. fix(sdk): refuse legacy stop while a transfer owns memory

Commit: `e7cfe65a741a`

**Intent and problem:** Stopping the telemetry task must not imply an in-flight DMA span has been released.

**What changed:** Append a BUSY lifecycle status without renumbering existing values; retain the task during active transport ownership and allow stop after confirmed release.

**Design rationale and trade-offs:** A stop request is not a completed cancellation. Returning BUSY keeps the API bounded and avoids guessing peripheral state or calling blocking abort code. The application explicitly retries after the real completion/abort callback.

**Validation:** The lifecycle regression failed when stop deleted the task during active ownership. It now verifies BUSY, running state and no delete, then successful stop after release. Native 10-suite and Python regression runs are recorded below.

**References:** [PRD lifecycle/ownership contracts](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md); [current v1 notes](docs/protocol/v1-implementation.md).

## 17. fix(protocol): reject oversized v1 frames before length arithmetic

Commit: `0baf0202b929`

**Intent and problem:** Enforce the frozen total-frame limit before arithmetic or caller memory access.

**What changed:** Reject payloads exceeding 512 minus framing overhead and unsupported types; preserve reserved device-info framing. Validate before writing output or adding lengths.

**Design rationale and trade-offs:** A 16-bit payload length can wrap the computed total and bypass a capacity check. Checking against the protocol bound first prevents that overflow and aligns producer and bounded-reader contracts without changing valid wire bytes.

**Validation:** A safe oversized-buffer case failed on the old framer. Oversized, UINT16_MAX and unsupported-type cases now reject without modifying output; original CRC and golden packets remain. Native 10-suite regression run and graph update follow this change.

**References:** [Frozen v1 maximum and types](docs/protocol/v1.md); [canonical constants](protocol/v1/wire_format.h); [PRD A1](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md).

## 18. fix(snapshot): derive CPU load from valid runtime intervals

Commit: `5011fe03c72b`

**Intent and problem:** Replace idle-hook invocation ratios with elapsed runtime accounting and avoid publishing unmeasured CPU values.

**What changed:** Use the actual idle handle/task generation and total runtime deltas, bound wrap/reset interpretation, reject incomplete task lists, copy borrowed names under scheduler suspension, expose sample validity/skipped count and force rebaseline after invalid samples. Remove idle-hook counters from load calculation.

**Design rationale and trade-offs:** Hook frequency is unrelated to elapsed CPU time. A common runtime clock and stable idle identity support an honest interval fraction. Invalid windows cannot be represented as a fresh v1 CPU value, so the telemetry loop suppresses them and resynchronizes. Holding scheduler suspension through bounded name copying protects borrowed TCB memory; it adds low-rate health cost and is not a recorder-hook path.

**Validation:** The known-load regression failed against old accounting. 75/25 percent intervals, unsigned wrap, reset, zero elapsed, idle reuse, borrowed names and capacity overflow now pass. Native 10/10 and Python 16/16 passed; graph refreshed. Real timing/load/clock validation remains a hardware gate.

**References:** [FreeRTOS V11.1 task API and runtime contracts](https://github.com/FreeRTOS/FreeRTOS-Kernel/blob/V11.1.0/include/task.h), TaskStatus_t, uxTaskGetSystemState, xTaskGetIdleTaskHandle; [runtime statistics](https://www.freertos.org/Documentation/02-Kernel/02-Kernel-features/08-Run-time-statistics); [implementation limits](docs/protocol/v1-implementation.md).

## 19. fix(encoder): force a keyframe when task identity is reused

Commit: `8665498ec74d`

**Intent and problem:** A task recreated with the same name must not inherit the previous task's delta baseline.

**What changed:** Compare internally captured RTOS handle/task-number identities as well as names when deciding whether a complete keyframe is required.

**Design rationale and trade-offs:** Name equality is not object identity. Internal generation tracking can force a safe v1 reconstruction boundary without putting pointer values on the wire. The host cannot recover precise generations from v1 bytes and therefore conservatively rebaselines at keyframes.

**Validation:** The same-name/new-generation regression failed with name-only topology matching. It now emits the literal expected complete keyframe; original golden payloads and native suite remain passing.

**References:** [FreeRTOS V11.1 TaskStatus_t](https://github.com/FreeRTOS/FreeRTOS-Kernel/blob/V11.1.0/include/task.h); [PRD task identity requirements](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md).

## 20. fix(protocol): number only frames accepted by the transport

Commit: `9c63179770af`

**Intent and problem:** Suppressed samples and BUSY submissions must not look like missing transmitted frames to the receiver.

**What changed:** Assign a dedicated 16-bit accepted-frame sequence in the real telemetry producer and advance only after transport acceptance. Keep header and keyframe payload sequence identical.

**Design rationale and trade-offs:** Snapshot acquisition and wire submission are different events. Decoupling their counters prevents false sequence gaps and supports correct host recovery. A failure after acceptance still consumes sequence and remains visible as possible loss.

**Validation:** A real encoder/framer/transport task test first failed with capture-based numbering. Four deterministic iterations now cover refused initial keyframe, accepted retry, unchanged suppression and accepted delta, expecting accepted sequences 0 and 1. All native suites and Python tests are rerun.

**References:** [PRD A1.3](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md); [v1 acceptance notes](docs/protocol/v1-implementation.md).

## 21. docs(sdk): record the legacy MCU software verification gate

Commit: `7985253db932`

**Intent and problem:** Separate completed cleanup and MCU software evidence from open hardware and later SDK tasks.

**What changed:** Update the current progress table while preserving the original P0 gate narrative as historical evidence.

**Design rationale and trade-offs:** Current status must not repeat the earlier uncommitted/not-started state after authorized implementation. Hardware evidence remains explicit and cannot be inferred from mocks.

**Validation:** Native CMake/Ninja/CTest passed 11/11 and repository checks passed; the latest root Python run passed 16/16.

**References:** [A1 plan](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md); [v1 implementation contracts](docs/protocol/v1-implementation.md).

## 22. feat(sdk): define the portable configuration ABI

Commit: `64e7e4a96f1b`

**Intent and problem:** Establish a kernel-independent modern SDK interface and reject incompatible application/archive configuration.

**What changed:** Add C/C++ public types, fixed ABI prefix, compile-time capacity checks and compatibility token, port declarations, configuration validation, separate static CMake target and native validation test.

**Design rationale and trade-offs:** A namespaced header path and separate target keep the no-argument v1 ABI distinct. Runtime categories can disable compiled features; they cannot enable missing capabilities. The versioned token is a compatibility check, while later manifests provide full content identity. Lifecycle declarations are implemented by the following focused commit.

**Validation:** The initial lifecycle/config regression could not compile because the modern headers were absent. The configuration target now builds under C99 strict warnings and rtostwin_config passes invalid ABI/size/token/category and NULL cases. Existing native suites and root Python tests passed before splitting the change into reviewable commits.

**References:** [PRD sections 7.1/7.2 and A2](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md); [A2-1 plan](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md).

## 23. feat(sdk): enforce safe lifecycle and fixed transfer ownership

Commit: `b6be60872690`

**Intent and problem:** Make modern initialization, stop and completion obey the same immutable-span contract as nonblocking hardware.

**What changed:** Implement idempotent lifecycle, coherent saturating stats, two fixed transport slots with retry retention, BUSY stop/reinit protection and synchronous completion support; add fake-port behavioral tests and a real C++ link smoke test.

**Design rationale and trade-offs:** Publishing ownership before calling an unmasked application backend handles inline completion without reusing accepted bytes. Pulling this foundation forward from A6 gives safe-stop tests real storage ownership instead of a test-only flag. Service/lifecycle are serialized by one task owner; normal IRQ completion uses the port lock. Full backend/framing behavior follows its owning tasks.

**Validation:** Initial test failed because the portable API was missing. Lifecycle regressions now cover bad config, repeated operations, refused starts, caller mutation, two slots, duplicate idle completion, error accounting and synchronous completion. CMake/Ninja/CTest passes 14/14 including legacy suites and C++ header/link smoke. Graph AST refreshed.

**References:** [Portable ABI contract](docs/architecture/portable-api.md); [PRD sections 7.1-7.3](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md).

## 24. fix(decoder): bound v1 frame lengths before buffering

Commit: `cdae3a77f68c`

**Intent and problem:** reject impossible headers before growing payload storage and recover sync scanning.

**What changed:** enforce 512-byte total/498-byte payload maximum, accepted v1 version/type set, count invalid headers; test boundary, 65535-byte advertisement, recovery and 512-byte device-info acceptance.

**Design rationale and trade-offs:** validate at the framing boundary; retain reserved device-info framing and frozen packet bytes. Bounded storage does not establish hardware transport performance.

**Validation:** test_decoder had four intended failures (oversize headers not rejected/counting absent; invalid type consumed following sync). GREEN: complete bridge suite, 20 passed.

**References:** protocol/v1/wire_format.h framing constants; docs/protocol/v1.md sections 2–5; existing raw golden decoder fixtures. graphify update . completed (generated graph remains unstaged).

## 25. fix(bridge): validate delta payloads before atomic apply

Commit: `4e19fdc8bdeb`

**Intent and problem:** make malformed deltas incapable of partially changing telemetry.

**What changed:** parse all fields into a bounded temporary update list, reject invalid tag/field combinations, missing task indices, duplicate tags and truncated values, then apply all updates and timestamp together. Added real packet builders and historical 16-task framing/state compatibility check.

**Design rationale and trade-offs:** validate-then-apply avoids a deep copy of every snapshot and retains exact frozen field widths. Diagnostics still count decoded packets; accepted telemetry is unchanged on failure. Recovery invalidation is the next focused change.

**Validation:** seven regressions failed on partial heap/task mutation or duplicate acceptance; historical 16-task compatibility passed as an existing-behavior guard. GREEN: complete bridge suite 28 passed, including golden raw fixtures. graphify update . completed.

**References:** docs/protocol/v1.md section 5.1/5.2, protocol/v1/wire_format.h tags, current state_manager parser.

## 26. fix(bridge): require keyframe recovery after discontinuities

Commit: `a7ee9eff3e2c`

**Intent and problem:** prevent sparse deltas reconstructing current state across lost/replayed packets.

**What changed:** per-manager modulo-16-bit continuity checks, explicit is_current state, malformed payload invalidation, last_update_applied indicator, historical values retained only as invalid evidence until next valid keyframe. New registry connection starts without current state.

**Design rationale and trade-offs:** forward gaps, duplicates and backward sequence transitions conservatively invalidate; 65535→0 remains contiguous. No boot identity is inferred. Loss diagnostics count observed events rather than estimated unavailable packet counts.

**Validation:** six expected continuity/current-state regressions; GREEN: complete bridge suite 35 passed, including sequence wrap and existing raw fixtures. graphify update . completed.

**References:** docs/protocol/v1.md sequence and keyframe/delta topology contract; task brief identity/recovery rulings; device_registry.remove lifecycle.

## 27. fix(bridge): derive task shares from contiguous runtime intervals

Commit: `1a0a6d50409b`

**Intent and problem:** replace misleading lifetime CPU fractions with coherent interval runtime shares.

**What changed:** derive unsigned-32-bit runtime increments only after contiguous deltas, normalize by observed total runtime increment, omit first/keyframe/zero/ambiguous intervals, clear after loss. Tests cover sequence/timestamp/runtime wrap, task turnover, zero and backward samples.

**Design rationale and trade-offs:** v1 has no runtime frequency, so runtime share is not calibrated CPU utilization; half-range ambiguity rejects large backward/reset-like counters. Every keyframe conservatively starts a new interval because task generations are unavailable. Unobservable same-name/slot identity changes remain a protocol limitation.

**Validation:** five regressions demonstrated missing interval state; GREEN: complete bridge suite 40 passed. graphify update . completed.

**References:** docs/protocol/v1.md uint32 runtime/timestamp fields and topology/keyframe rule; integration ruling on absent counter frequency/identity.

## 28. fix(metrics): retire stale labels and export interval runtime shares

Commit: `a3559d82583f`

**Intent and problem:** stop exposing removed/untrusted tasks or lifetime runtime fractions as current metrics.

**What changed:** both exporters retire invalid-device telemetry, retain only loss diagnostics while invalid, emit validated interval shares, add task_index labels so duplicate names do not collapse slots, and use a bounded observed-event fraction denominator. Prometheus removes disappeared labels; OTLP snapshots use a lock and local provider, support an injected real MetricReader and shut down their owned provider.

**Design rationale and trade-offs:** real OTel InMemoryMetricReader exercises SDK collection without external network or runtime stubs. Current task slot+name is a label, not a boot/task-generation identity. Metric names retained; task label schema and ratio meanings intentionally corrected. Word-based stack metric retains existing 4-byte target assumption; v1 lacks word size.

**Validation:** five Prometheus behavior regressions; initial OTLP setup exposed absent reader injection, then after enabling real SDK collection nine combined behavior failures (OTLP task removal was already correct). Test reader filtered its own SDK telemetry after an unrelated HistogramDataPoint was observed. GREEN: complete bridge suite 50 passed. graphify update . completed.

**References:** existing exporter metric contract; docs/protocol/v1.md runtime and task field semantics; installed opentelemetry SDK MetricReader/MeterProvider and prometheus_client Gauge APIs; no external guidance was needed.

## 29. fix(bridge): propagate frame rejection boundaries through exporters

Commit: `0c44cf6a852a`

**Intent and problem:** make loss handling correct within batched reads and when corruption emits no decoded packet.

**What changed:** attach cumulative rejection provenance to each decoded packet, consume counts exactly once in StateManager, remove batch-wide gap-count comparisons, retire metrics on trailing/all-corrupt reads, reset OOM history at loss/keyframe boundaries, and ignore reserved device-info payloads without adding fabricated fresh heap samples.

**Design rationale and trade-offs:** per-packet provenance prevents a later batch error invalidating an earlier recovering keyframe. One corrupt frame and its later observed sequence discontinuity are separate observed events, not a claimed exact lost-frame count. Added OOMAnalyzer.reset is a narrow production lifecycle method used by the real bridge; forecasting algorithm is unchanged.

**Validation:** four intended pipeline failures after correcting a test's mixed timestamp units (CRC-only stale samples, double batch gap attribution, missing rejection diagnostic, reserved-type OOM sample). GREEN: complete bridge suite 54 passed, real parser/state/Prometheus/OTel/OOM components. graphify update . completed.

**References:** canonical v1 CRC and reserved-device-info contract; current bridge call chain; task brief loss/export invalidation requirement.

## 30. fix(bridge): reset current telemetry on reconnect and timeout

Commit: `fdbaffd359eb`

**Intent and problem:** prevent new serial connections and offline devices inheriting old decoder/state/exported values.

**What changed:** reset partial bytes and decoder sequence diagnostics at session boundaries; retire registry/exporter/OOM state on serial read failure or offline timeout; retry serial open at 0.5-second intervals; close transport and owned OTLP provider on shutdown; stdin EOF ends the bridge cleanly.

**Design rationale and trade-offs:** one loop owns one device connection. Actual reconnect and timeout paths are tested with real decoder/registry/exporters/OOM; only external serial actions and HTTP listener are replaced in labelled test fixtures. This is software lifecycle proof, not physical unplug/replug evidence. Returning deltas are ignored until a keyframe; diagnostics restart with the connection.

**Validation:** three intended failures (serial exception terminated loop, timeout retained state, decoder lacked reset). GREEN: complete bridge suite 57 passed. graphify update . completed.

**References:** DeviceRegistry offline-timeout policy in config.py; pyserial SerialException contract already used by bridge; task brief reconnect/current-label requirement.

## 31. fix(bridge): reject contradictory keyframe headers atomically

Commit: `a449a6821027`

**Intent and problem:** ensure outer framing and repeated keyframe snapshot metadata describe the same observation.

**What changed:** reject repeated sequence/timestamp mismatches before replacing telemetry; preserve historical telemetry as invalid and await a valid keyframe.

**Design rationale and trade-offs:** canonical producer repeats identical snapshot-owned metadata, so this rejects contradictory malformed inputs without changing frozen valid bytes or historical 16-task acceptance.

**Validation:** both sequence and timestamp mismatch tests replaced valid state unexpectedly. GREEN: full repository Python collection 60 passed. graphify update . completed.

**References:** docs/protocol/v1.md sections 4/5.1 and canonical emitter framing/snapshot metadata contract.

## 32. fix(decoder): rescan bounded rejected candidates for following frames

Commit: `159cf01fa240`

**Intent and problem:** recover the next valid keyframe when a truncated/bad candidate has consumed its sync bytes.

**What changed:** after header/CRC rejection, replay only the bounded candidate suffix through sync search; queue multiple recovered frames in wire order. Valid outer frames keep embedded sync/frame-shaped payload bytes unchanged. Batch API drains recovery backlog, reset clears it.

**Design rationale and trade-offs:** rescanning only after rejection preserves accepted binary payload semantics; speculative early sync would misdecode a valid device-info payload. A still-incomplete candidate must finish or expire before its embedded sync can be adjudicated; serial offline timeout clears such candidates. All candidate payload buffers remain capped at 498 bytes; host recovery work is bounded by the 512-byte candidate, not a hardware WCET claim.

**Validation:** truncated candidate and CRC-failed outer candidate both lost valid inner/following frames. GREEN: complete bridge suite 62 passed; valid outer-frame payload compatibility guard passes. graphify update . completed.

**References:** docs/protocol/v1.md framing/CRC coverage; task requirement to resynchronize at a valid keyframe without changing frozen v1 bytes.

## 33. docs(protocol): specify host recovery and metric contracts

Commit: `47176cf5a43a`

**Intent and problem:** make changed recovery/metric semantics reviewable and preserve frozen raw compatibility evidence.

**What changed:** recovery notes cover limits, historical16 compatibility, atomic rejection, session/currentness, task_index labels, interval shares, observed-event fraction, OOM reset and software-only evidence. Add literal frozen keyframe/delta/corrupt replay at four read sizes, including recovery.

**Design rationale and trade-offs:** doc-only semantics and compatibility guards require no new production behavior. Original Python/dashboard authorship is not attributed to the user; historical evidence bytes remain untouched.

**Validation:** full repository Python collection 71 passed (70 bridge tests + config test); fixed raw replay 8 cases passed; direct legacy runner 10/10 passed; repository checks passed (394 original paths / 262 immutable files / 62 active links / 10 native lists); host-debug configure/build succeeded and CTest 10/10 passed on base native branch. CMake initially absent from PATH; rerun with parent-provided D:/rtostwin-tools/p0/cmake/data/bin and D:/rtostwin-tools/p0/bin succeeded. Parent owns integrated 11-suite native gate with newer MCU commits.

**References:** docs/protocol/v1.md literal section-6 vectors; protocol/v1/wire_format.h; implemented parser/state/exporter contracts.

## 34. fix(bridge): preserve first-frame fragments until real timeout

Commit: `c680ee601a87`

**Intent and problem:** Keep valid initial/reconnect keyframes fragmented across serial reads until the actual offline deadline.

**What changed:** Initialize the pending device timeout from registration time; add production-loop first/reconnect fragmentation and genuine stalled-partial expiry regressions.

**Design rationale and trade-offs:** The first reviewed implementation used a zero last-seen timestamp before any complete packet, causing immediate expiry against host uptime. Arrival-based registration starts the deadline without extending freshness indefinitely on arbitrary noisy bytes. Independent scoped re-review accepted the fix.

**Validation:** Eight production-loop failures reproduced RED; focused transport12/12 and bridge79/79 GREEN. After local integration root Python80/80 and repository checks passed.

**References:** [Host recovery contract](docs/protocol/v1-recovery.md); DeviceRegistry registration/offline-timeout policy and real run_bridge tests.

## 35. docs(ledger): explain each host recovery change and its verification

Commit: `32b4e38b4af5`

**Intent and problem:** Make the integrated host commits individually navigable from the requested root commit ledger.

**What changed:** Record all host recovery commit hashes with their original intent, exact behavior, design rationale, regression evidence and references, including the independent review correction.

**Design rationale and trade-offs:** Host code commits remain small and focused; a separate documentation checkpoint gathers the review record without rewriting implementation history.

**Validation:** Each subject was reconciled to the integrated local git history; root Python passed80/80 and repository contracts passed after integration.

**References:** [Host recovery notes](docs/protocol/v1-recovery.md); [commit ledger](commit_legder.md).

## 36. feat(port): preserve nested Cortex-M interrupt masks

Commit: `7d2103b43ada`

**Intent and problem:** Provide a bounded single-core lock that restores the caller interrupt mask, including already-masked IRQ callers.

**What changed:** Add optional CMSIS-based Cortex-M PRIMASK save/disable/restore port, actual-source native nested-mask regression, and port integration constraints.

**Design rationale and trade-offs:** Restoring the saved PRIMASK avoids re-enabling interrupts in nested contexts. It supports M0+ without BASEPRI or compiler atomics and keeps NMI/fault/SMP outside the normal recording contract. The core does not silently select this application-owned port.

**Validation:** The lock test first failed to link missing port functions. Native rtostwin_lock now passes initially0/1 and nested restore. Pinned Arm GNU13.3.Rel1 with CMSIS5.9.0 headers compiles M0+/M4 probes; inspected assembly contains MRS PRIMASK/CPSID/MSR PRIMASK and no runtime helpers. AST graph refreshed. Hardware duration remains pending.

**References:** [Arm CMSIS register access](https://arm-software.github.io/CMSIS_6/main/Core/group__Core__Register__gr.html); [Port contract](docs/architecture/ports.md).

## 37. feat(clock): detect invalid counter intervals and announce epochs

Commit: `07bce8cefe49`

**Intent and problem:** Extend bounded 32-bit clocks without inventing elapsed time after missed wraps, and expose explicit frequency/sleep epochs.

**What changed:** Add checked counter-extension helper, independent servicing guard contract, latched unknown time, coherent epoch/frequency API and discontinuity stats; connect reset to successful lifecycle init.

**Design rationale and trade-offs:** A raw32counter cannot distinguish multiple wraps from silence. An independently monotonic guard and a conservative declared bound provide the missing evidence. Invalid state stays unknown until explicit reset; epoch exhaustion cannot wrap silently. Wire metadata is deliberately left for A4 rather than claiming an epoch API alone fixes host reconstruction.

**Validation:** New clock tests initially failed because the API was absent; a further unknown-guard regression failed on actual unchecked behavior before correction. Tests now pass wrap/coherent64value, servicing violation, backward/unknown guard, reset latch, frequency/sleep epochs and invalid calls. Clock/lifecycle CTest2/2 passes; AST refreshed.

**References:** [Port servicing/epoch contract](docs/architecture/ports.md); [PRD7.2 and A2/A4](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md).

## 38. feat(clock): add guarded timer and capability-gated DWT ports

Commit: `12017d701287`

**Intent and problem:** Provide explicit clock choices for both no-DWT and DWT Cortex-M devices without silently assuming cycle-counter support.

**What changed:** Add application-counter timer port, opt-in CMSIS DWT port, capability type, coherent masked sampling and actual-source native/register tests plus a compile-failure capability test.

**Design rationale and trade-offs:** An application-owned timer supports M0+; DWT requires a reviewed capability and real device header. DWT initialization preserves an existing count and never appropriates SysTick. Both clock readers latch unknown after a violated independent guard contract, requiring explicit reset and epoch announcement.

**Validation:** Timer test initially lacked the public clock-port header; DWT test failed to link its missing implementation. Native clock/port tests4/4 pass including wrap and unknown intervals. Arm GNU13.3.Rel1 compiles M0+ timer/core and real CMSIS5.9.0 M4 DWT probes; nm shows no atomic or ABI runtime helper references. Complete CTest19/19 and Python82/82 passed before this focused split.

**References:** [Port contracts](docs/architecture/ports.md); [CMSIS5.9.0 core headers](https://github.com/ARM-software/CMSIS_5/tree/5.9.0/CMSIS/Core/Include); [PRD7.2](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md).

## 39. feat(port): require explicit manual application bindings

Commit: `d20711e7b7e1`

**Intent and problem:** Let unrelated applications supply clock, locking and nonblocking uplink functions without editing the core or inheriting hidden initialization.

**What changed:** Add a small application callback forwarding port and declaration template, actual link/run smoke test and missing-header negative compile test.

**Design rationale and trade-offs:** Link-time required callbacks keep ownership visible and make unsupported or missing integration fail clearly. Applications retain hardware, IRQ, scheduler and callback initialization. The template supplies declarations only, never working-looking success behavior.

**Validation:** Manual binding negative compile fails with actionable missing-header diagnostic; actual port source forwards64bit time, saved-mask state and BUSY correctly in native test. Prior full suite19/19 CTest and82/82 Python includes these cases; no production change followed.

**References:** [Manual application port guide](docs/architecture/ports.md); [Portable port contract](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md).

## 40. feat(freertos): validate the reference kernel adapter configuration

Commit: `aca5c8aa44ed`

**Intent and problem:** Establish an optional versioned FreeRTOS integration without exposing kernel types or replacing application hooks.

**What changed:** Add the adapter target/header/configuration diagnostics, lifecycle attachment validation, application idle/overflow hook coexistence link test and invalid-version/SMP/trace compile regressions.

**Design rationale and trade-offs:** Only FreeRTOS11.1.0 single-core is declared reviewed. Adapter headers remain freestanding; real kernel/config headers stay private. Attachment currently validates compatibility/lifecycle; selected event hooks arrive in A4-3 and are not falsely claimed now. No idle or overflow hook is silently interposed.

**Validation:** Initial adapter compile failed for missing public header and four configuration regressions failed for absent diagnostics. Native adapter test and4negative configuration probes now pass. Pinned Arm13.3.Rel1 compiles the adapter against actual FreeRTOS11.1.0 headers/ARM_CM4F configuration. Graph refreshed; complete firmware build is the next separate gate.

**References:** [FreeRTOS integration guide](docs/guides/freertos-integration.md); [FreeRTOS-Kernel11.1.0](https://github.com/FreeRTOS/FreeRTOS-Kernel/tree/V11.1.0); [A2-3 plan](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md).

## 41. fix(freertos): honor the configured v1 runtime counter type

Commit: `84378d4f2e9a`

**Intent and problem:** Compile health capture against the exact FreeRTOS runtime-counter pointer type rather than assuming every32bit typedef is identical.

**What changed:** Use configRUN_TIME_COUNTER_TYPE for the kernel output variable and mock declarations; add native compile regression with an alternate configured unsigned long type.

**Design rationale and trade-offs:** Equal width does not make uint32_t* and unsigned long* compatible. Preserve the existing explicit32bit v1 restriction and unchanged wire arithmetic while honoring the kernel signature. On LP64 hosts the same regression expects the explicit64bit width rejection.

**Validation:** Regression failed with incompatible-pointer diagnostics on the supported32bit long compiler before the fix. It now passes alongside the15task compile guard and all11 legacy native suites. Graph refreshed.

**References:** [FreeRTOS11.1.0 task.h](https://github.com/FreeRTOS/FreeRTOS-Kernel/blob/V11.1.0/include/task.h); [v1 accounting notes](docs/protocol/v1-implementation.md).

## 42. build(arm): validate pinned Cortex-M architecture selections

Commit: `082550a6a450`

**Intent and problem:** Provide the reproducible compiler flags needed to build complete reference firmware without an IDE.

**What changed:** Add ArmGNU13.3.Rel1 toolchain with explicit CPU/FPU/float-ABI validation and fresh-directory selection guard; test invalid combinations before compiler discovery.

**Design rationale and trade-offs:** A2firmware builds require the A3toolchain foundation, so this narrow build component is pulled forward. Compiler recognition is recorded as compile-only evidence, not supported-board certification. Invalid architecture choices fail early instead of yielding a plausible wrong-ABI archive.

**Validation:** CMake first failed because the toolchain file was absent. Current core archives build for M0/M0+/M3/M4/M7/M23/M33 with pinnedGCC13.3.1. Four negative architecture tests pass; no hardware execution claimed.

**References:** [ArmGNU13.3.Rel1 release](https://support.arm.com/documentation/109845/13-3-Rel1); [A2/A3 dependency plan](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md).

## 43. build(deps): pin reference compiler and firmware source identities

Commit: `72559a5ea71e`

**Intent and problem:** Make reference firmware reproducible from public dependencies instead of an unrecorded local IDE workspace.

**What changed:** Record exact peeled kernel/CMSIS/STM32/TI commits, reference toolchain archives and official SHA256 values; document explicit provisioning, license notices and offline build boundaries.

**Design rationale and trade-offs:** Exact commit/archive identities survive mutable tags and distinguish provisioned tooling from shipped SDK code. Windows tools are locally verified; the Linux checksum alone does not claim a Linux build. No normal configure/build automatically downloads dependencies.

**Validation:** Windows compiler archive matches official SHA256 and reportsGCC13.3.1; public git tags were resolved to peeled commits and the provisioned kernel/CMSIS/STM32/TI checkouts match. JSON parse and whitespace checks pass.

**References:** [Dependency lock](dependencies.lock.json); [Provisioning guide](docs/guides/dependencies.md); official Arm13.3.Rel1 checksum metadata and upstream repository license files.

## 44. build(examples): add a static FreeRTOS reference application foundation

Commit: `06fc4d70fa35`

**Intent and problem:** Make reference firmware use explicit pinned dependencies and application-owned static task/hook storage.

**What changed:** Add dependency revision/dirty-source checks, shared reference kernel target/configuration, static application/idle memory and a lifecycle/clock-service application.

**Design rationale and trade-offs:** The same small application can compile against two vendors without putting kernel/vendor types in public SDK headers. It allocates its own task storage, preserves application hooks, disables tickless sleep for the initial clock contract and records assertion failures without formatting. Event recording is introduced by A4; this initial image is a lifecycle/build smoke application.

**Validation:** The F401 firmware build first failed because the complete example did not exist. With this foundation plus board sources, the actual FreeRTOS11.1.0/CM4F image links under pinnedArmGNU13.3.Rel1. Full source versions match the dependency lock; physical behavior remains pending.

**References:** [Pinned dependencies](dependencies.lock.json); [FreeRTOS integration](docs/guides/freertos-integration.md); upstream FreeRTOS static allocation interfaces and ST startup constructor contract.

## 45. build(f401): link complete reference firmware from pinned sources

Commit: `e19c6fc0e7c0`

**Intent and problem:** Replace dependence on an absent external CubeIDE project with a reproducible command-line F401 firmware image.

**What changed:** Add application-owned clock/LED/UART interrupt bindings, SRAM/flash/linker layout, explicit F401 hard-float build configuration and complete build/integration instructions using pinned upstream startup/system sources.

**Design rationale and trade-offs:** Clock, vectors and hardware ownership remain in the reference application. Ready loops are bounded; unsupported bootloader clock state fails clearly. UART bytes are released only on transmission complete. This first image is explicitly lifecycle/build smoke; event production and DMA are later task work, with physical capture/performance unclaimed.

**Validation:** Initial example configure failed because the source directory was absent. Actual Arm13.3.Rel1/FreeRTOS11.1.0/CMSIS5.9.0/ST2.6.10 build now links ELF/BIN/map with GNU build ID. Latest whole-image size is5412text/12data/4408bss including application/kernel/stacks; it is not an incremental SDK footprint measurement. Graph refreshed.

**References:** [F401 build guide](examples/stm32f401re/README.md); [ST RM0368](https://www.st.com/resource/en/reference_manual/rm0368-stm32f401xbc-and-stm32f401xde-advanced-armbased-32bit-mcus-stmicroelectronics.pdf); [Pinned source identities](dependencies.lock.json).

## 46. feat(tools): measure linked ELF resource deltas

Commit: `eb29f0d4190e`

**Intent and problem:** replace missing/map-only footprint inference with linked enabled/baseline evidence.

**What changed:** stdlib ELF32/ELF64 executable parser validates PT_LOAD mappings; file-backed allocated sections count load-image bytes including initialized RAM LMAs; static and retained .noinit RAM are separate; caller-stack and unlinked RTOS storage default to unknown; input SHA-256 provenance.

**Design rationale and trade-offs:** no external binary dependency; load-image accounting excludes ELF metadata and inter-section holes. This is a bare-metal image accounting contract, not identification of a board memory map or physical flash erase granularity. ET_REL, absent/corrupt/baseline-mismatched inputs fail.

**Validation:** RED: `python -m pytest tests/cli/test_resource_tools.py -q` — 3 intended missing-tool failures. GREEN: same — 3 passed; `python -m pytest -q -p no:cacheprovider` — 83 passed; `git diff --check` passed.

**References:** portable SDK PRD A1.6 and section 9; implementation plan A1-3; ELF gABI program-header/section-header fields (PT_LOAD physical address, SHF_ALLOC/WRITE, SHT_NOBITS).

## 47. feat(tools): attribute linked resources to explicit objects

Commit: `f50db2ef7e6e`

**Intent and problem:** expose selected-object attribution separately from complete linked differential.

**What changed:** explicit portable lifecycle/config/transfer and compatibility rtostwin/core/driver stem coverage, archive/CMake .c.obj recognition; GNU-map heading/discard separation; output-section-based accounting; exact section/address/object de-duplication; unmatched selectors and input hashes.

**Design rationale and trade-offs:** selected rows are validated against ELF allocated ranges. Same-size allocations at different addresses remain distinct. Missing paired maps and unrecognized map formats fail. GNU ld is the explicit supported map syntax; absent maps leave attribution null, with linked totals still available. Shared-driver deltas can be selected and always enter the complete image delta.

**Validation:** RED: resource tools — 2 intended failures (missing map kwargs/attribution field), 3 existing passes. GREEN: `python -m pytest tests/cli/test_resource_tools.py -q` — 5 passed; full `python -m pytest -q -p no:cacheprovider` — 85 passed; diff check passed.

**References:** PRD A1.6, section 9; A1-3 task; GNU ld linked map format.

## 48. feat(tools): separate allocation audit evidence scopes

Commit: `afac865a5467`

**Intent and problem:** keep explicit source inspection, undefined-symbol inspection and runtime interposition separate.

**What changed:** exact source lists/hashes and allocation identifiers; remove comments/string/character literals before call-like matching with original line positions; default compatibility coverage includes lifecycle, all core sources, hooks and STM32 glue. Full mode requires an existing unstripped linked ELF; decoded undefined symbols have their own coverage/status. Runtime is always explicitly not-run.

**Design rationale and trade-offs:** conservative source matching also flags declarations/inactive branches and never claims preprocessor/call-graph proof. Undefined scans cannot discover resolved/static/indirect calls. No input permits a zero-allocation blanket conclusion. Explicit source-only mode is permitted and unmistakable.

**Validation:** RED: resource tests — 2 missing-audit-tool failures, 5 previous passes. Independent isolated test exposed a test-loader import-order dependency; corrected helper to use package-qualified module identity. GREEN: isolated full-audit test passed; `python -m pytest -q -p no:cacheprovider` — 87 passed; diff check passed.

**References:** PRD A1.6/A5 allocation acceptance; A1-3; ELF gABI symbol table SHN_UNDEF.

## 49. fix(tools): account load padding and modernize audit wrappers

Commit: `427e323d978b`

**Intent and problem:** count real linker load padding and route compatibility entry points through one implementation.

**What changed:** PT_LOAD file ranges include flash padding with separate allocated-section/padding fields; GNU COMMON storage rows are recognized; both PowerShell scripts delegate to Python and propagate exit codes. Measurement requires enabled/baseline ELF and paired optional maps. Compatibility no-argument audit explicitly selects v1 source-only coverage. Modern default source coverage uses direct .c files only in supported core/cortex_m/application roots, reports missing/empty roots and exits 2 for coverage gaps.

**Design rationale and trade-offs:** preserve old MapFile argument position but reject its old map-only zero-cost assumption. Distinct compatibility selection avoids duplicate/third-party/test scans. Root-owned A2 clock/port additions will automatically enter supported source-root coverage after integration.

**Validation:** RED: resource tests first showed COMMON omission and old wrapper rejecting ElfFile (2 failures); padding fixture showed 20 vs expected 28 flash bytes (1 failure); supported-root coverage test showed missing API (1 failure). GREEN: resource tests 11 passed; full Python suite 91 passed; diff check passed.

**References:** PRD A1.6/section 9; A1-3; parent request for A2 source coverage.

## 50. fix(tools): include reserved RAM and verify real Arm links

Commit: `120ace3569c2`

**Intent and problem:** account reserved linker RAM padding and test against a real executable toolchain.

**What changed:** PT_LOAD RAM spans include linker-reserved gaps with a separate padding field; retained .noinit remains separate. A real Arm C fixture is compiled and linked with explicit linker MEMORY/SECTIONS; exact static/retained deltas and objdump section VMA/LMA are compared. Verified nonallocated GNU-map .comment/debug rows are excluded from runtime/load attribution.

**Design rationale and trade-offs:** generated Arm fixture is linked software evidence, not application/board measurement. SRAM-only loader targets and nonstandard retention names need an explicit reviewed linker convention.


**Validation:** RED: synthetic RAM layout reported 24 instead of expected 28 (1 failure). Real linked fixture then exposed incorrect rejection of .comment outside allocated sections (1 failure). GREEN: `ARM_NONE_EABI_GCC=<external executable> python -m pytest tests/cli/test_resource_tools.py -q` — 13 passed; full Python suite with same compiler — 93 passed; diff check passed.

**References:** ELF gABI PT_LOAD p_filesz/p_memsz/p_paddr; PRD section 9 padding requirement; A1-3.

## 51. docs(tools): define resource and allocation evidence scopes

Commit: `e4c445516615`

**Intent and problem:** make accounting conventions and remaining evidence gates reproducible and reviewable.

**What changed:** measurement guide covers pinned enabled/disabled inputs, ELF load/runtime accounting/padding, source/undefined/runtime evidence, shared drivers, object/source coverage, CLI/wrappers, real-toolchain verification and limitations.

**Design rationale and trade-offs:** no universal board footprint claim. Explains SRAM-only/custom-retention/TLS/overlay conventions, nonallocated reservations, same-stem ownership ambiguity, and absent runtime stack/RTOS evidence. Existing evidence bytes remain untouched.

**Validation:** Validation: `python tools/check_repository.py` passed (394 original paths/262 immutable files/62 links/11 native source lists). Human guide prose does not receive behavior-mirroring tests; actual CLI/wrapper executions are covered below.

**References:** portable SDK PRD A1.6, A5 and section 9; A1-3 task; ELF gABI sections/program headers/symbol tables; GNU ld map output; Arm GNU Toolchain 13.3.Rel1.

## 52. fix(tools): respect map output allocation identity

Commit: `46bee320684b`

**Intent and problem:** GNU ld output-section identity now controls input-row classification when present. A nonallocated output is excluded before address containment. Without an output header, explicit nonallocated section identity also precedes allocation-address matching; two same-address sections no longer turn comments into flash.

**What changed:** GNU ld output-section identity now controls input-row classification when present. A nonallocated output is excluded before address containment. Without an output header, explicit nonallocated section identity also precedes allocation-address matching; two same-address sections no longer turn comments into flash.

**Design rationale and trade-offs:** ELF output-section SHF_ALLOC identity is stronger evidence than overlapping VMAs. Headerless rows use the existing explicit nonallocated section names as a conservative fallback. Real GNU-map output context still permits differently named input sections inside an allocated output.

**Validation:** RED command: `python -m pytest tests/cli/test_resource_tools.py -q -k 'flash_zero or output_context'` — 3 failed, 13 deselected; all showed attributed 4 flash bytes instead of 0 while linked totals stayed 20. GREEN command: external ARM_NONE_EABI_GCC configured, `python -m pytest tests/cli/test_resource_tools.py -q` — 16 passed, including real Arm link and GNU-map verification; `git diff --check` passed.

**References:** reviewer round 1 Important finding 1; GNU ld output/input map structure; ELF SHF_ALLOC contract.

## 53. fix(tools): reject overflowing ELF address ranges

Commit: `7db7b554ca67`

**Intent and problem:** validate every load segment's virtual and physical memory range, plus every section's virtual range, against the ELF class width before PT_LOAD mapping/accounting. Half-open ranges ending exactly at 2**32 or 2**64 remain valid; one-byte-over segment physical and section ranges fail.

**What changed:** validate every load segment's virtual and physical memory range, plus every section's virtual range, against the ELF class width before PT_LOAD mapping/accounting. Half-open ranges ending exactly at 2**32 or 2**64 remain valid; one-byte-over segment physical and section ranges fail.

**Design rationale and trade-offs:** Python's arbitrary-precision integer arithmetic must not authorize addresses wider than the binary's ELF class. A PT_LOAD physical memory range includes p_memsz; initialized load bytes are necessarily contained because p_filesz <= p_memsz was already required. No guessed/wrapped byte counts are returned for corrupt inputs.

**Validation:** RED command: `python -m pytest tests/cli/test_resource_tools.py -q -k 'address_overflow or last_addressable'` — 6 failed (accepted overflows), 2 passed (valid exact-end boundaries), 16 deselected. The section fixture uses a nonallocated section so file bounds/PT_LOAD containment cannot accidentally mask the address-overflow defect. GREEN command: external ARM_NONE_EABI_GCC configured, `python -m pytest tests/cli/test_resource_tools.py -q` — 24 passed. Physical/section overflow literals tightened to one byte past the address-space end before the final 24-pass run. `git diff --check` passed.

**References:** reviewer round 1 Important finding 2; ELF32/ELF64 address and size widths; existing corrupt-input error contract.

## 54. fix(tools): recognize dotless map output sections

Commit: `80f00e1e302c`

**Intent and problem:** accept arbitrary nonwhitespace output-section names at column zero, then resolve their exact identity against ELF sections using the existing checked candidate/ambiguity logic. The input-row scope and all accounting semantics remain unchanged.

**What changed:** accept arbitrary nonwhitespace output-section names at column zero, then resolve their exact identity against ELF sections using the existing checked candidate/ambiguity logic. The input-row scope and all accounting semantics remain unchanged.

**Design rationale and trade-offs:** ELF section identity, rather than punctuation convention, defines output context. Both GNU ld one-line and wrapped output formats are accepted. No expanded input-source/object scope.

**Validation:** RED command: `python -m pytest tests/cli/test_resource_tools.py -q -k dotless` — 2 failed, 24 deselected; both reproduced `ValueError: Map allocation outside ELF allocated output section: .data.control sdk/lifecycle.o`. GREEN command: external ARM_NONE_EABI_GCC configured, `python -m pytest tests/cli/test_resource_tools.py -q` — 26 passed in 1.38 s, including flash-at-zero nonallocation, ELF overflow boundaries, real Arm link/objdump and wrapper coverage. No full-suite repeat requested for this narrow map-header fix; prior final full suite remains 104 passed before these two new cases. Validation: `git diff --check` passed; `graphify update .` passed (525 nodes/839 edges); `python tools/check_repository.py --graph` passed (525 nodes/86 current source paths; 394 original paths/262 immutable files/62 links/11 native source lists). Worktree clean; generated graph ignored/unstaged.

**References:** round-2 scoped Important finding; GNU ld arbitrary output-section naming; ELF section-name table identity.

## 55. fix(build): include the reference M0 kernel assembly port

Commit: `d57b6ca5008e`

**Intent and problem:** Link the actual FreeRTOS11.1.0 M0 port rather than relying on CM4-only source assumptions.

**What changed:** Explicitly disable optional MPU in the reference configuration and include portasm.c when supplied by the pinned kernel port.

**Design rationale and trade-offs:** The11.1 M0 port separates handler/mask assembly into a second source and requires an MPU choice. Explicit configuration and source coverage resolve the real link errors without inventing mask/scheduler stubs or modifying upstream sources.

**Validation:** The MSPM0 build exposed missing configENABLE_MPU and unresolved ulSetInterruptMask/vClearInterruptMask/vStartFirstTask. With these corrections and the board DriverLib dependency, real M0+ ELF/BIN links. The existing F401 image rebuilds unchanged at5412text/12data/4408bss.

**References:** [FreeRTOS11.1.0 ARM_CM0 port](https://github.com/FreeRTOS/FreeRTOS-Kernel/tree/V11.1.0/portable/GCC/ARM_CM0); [Reference configuration](examples/common/freertos/FreeRTOSConfig.h).

## 56. build(mspm0): link the no-DWT second-vendor reference image

Commit: `7980fd747f44`

**Intent and problem:** Verify portable clock/locking and real kernel integration on a second vendor and Cortex-M0+ instruction set.

**What changed:** Add pinned TI startup/DriverLib build, application-owned SYSOSC/TIMG12/LED configuration, explicit SRAM/flash linker symbols and command-line guide. Physical transport returns UNSUPPORTED until its A6 implementation.

**Design rationale and trade-offs:** The32bit TIMG12 clock avoids assuming DWT on M0+. Kernel/vendor sources remain external pinned dependencies; selected DriverLib is a separate target with original notices and source unchanged. The initial lifecycle image is labeled honestly, including its pending physical backend and guard/hardware limitations.

**Validation:** The real build exposed missing MPU selection, split kernel assembly and TI delay dependency; each actual failure was resolved through declared sources/configuration. Final Arm13.3.Rel1 image links with4716text/8data/4384bss including application/kernel/stacks, not an SDK-only measurement. AST refreshed; hardware operation remains pending.

**References:** [MSPM0 build guide](examples/ti_mspm0g3507/README.md); [TI data sheet](https://www.ti.com/lit/gpn/mspm0g3507); [Pinned source identities](dependencies.lock.json).

## 57. docs(ledger): explain resource audits and review corrections

Commit: `c30d8f447739`

**Intent and problem:** Keep each integrated resource/audit commit and review fix individually navigable.

**What changed:** Backfill detailed root ledger entries for all9focused audit commits, including malformed ELF and map-identity regressions.

**Design rationale and trade-offs:** The code history stays focused; this separate checkpoint records evidence and trade-offs without rewriting those commits.

**Validation:** Subjects reconcile to integrated local history; independent scoped review approved round2 and root Python117/117 passed with real Arm fixture.

**References:** [Measurement guide](docs/guides/measurement.md); [A1 implementation plan](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md).

## 58. docs(sdk): record reference builds and current software gates

Commit: `b94e01d5080c`

**Intent and problem:** Provide current, attributable build evidence without presenting native/link results as board or resource-budget proof.

**What changed:** Update task status and preserve initial F401/MSPM0 ELF hashes, source hashes, build IDs, compiler/dependency provenance and whole-image sizes.

**Design rationale and trade-offs:** Initial lifecycle image linking is a real reproducibility result; event streaming, physical transports and hardware timing remain separate pending work. Explicit gates prevent inheriting old footprint/CPU claims.

**Validation:** Both pinned reference images rebuilt; GNU size/readelf and SHA256 captured; repository preservation/link/source checks pass. Current full software runs20CTest/117Python pass.

**References:** [Current progress](docs/reports/portable-sdk-progress.md); [Initial A2 build evidence](evidence/portable-sdk/builds/2026-11-09-a2-initial.json).

## 59. build(sdk): install matching headers and exported CMake targets

Commit: `f6ba189eff50`

**Intent and problem:** Let an unrelated application consume a configured SDK archive through find_package or source integration without silently changing its ABI.

**What changed:** Install public/generated headers and archive, export RTOSTwin::rtostwin and optional FreeRTOS adapter, validate package architecture/configuration and add a real external consumer with space-path and mismatch tests.

**Design rationale and trade-offs:** The generated build configuration travels with the archive; compile-time conflicts fail before a misleading image, with runtime validation retained. Explicit32bit fingerprint masking makes preprocessor and C arithmetic agree; a correct-fingerprint regression exposed that mismatch before correction. Public enum width is checked to reject short-enum ABI changes.

**Validation:** The external consumer initially failed to find the absent package. Installation now builds/links/runs through paths with spaces using a32slot package; wrong capacities/fingerprint fail. Correct expected fingerprint initially failed and is now green after32bit masking. Package tests4/4 and CTest20/20 pass; graph refreshed. Arm package matrix and explicit v1 target are the next A3-1 increments.

**References:** [Build/consumer guide](docs/guides/building.md); [CMake package export documentation](https://cmake.org/cmake/help/latest/guide/importing-exporting/index.html); [A3-1 plan](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md).

## 60. fix(abi): use fixed-width public status storage

Commit: `b98977cde4f5`

**Intent and problem:** Keep the public status/poll layout stable under Arm compilers that use short enums by default.

**What changed:** Replace compiler-dependent public enum storage with uint32_t plus named enum constants, and add a short-enum compilation/layout regression.

**Design rationale and trade-offs:** The earlier enum-width rejection prevented valid pinned Arm builds. Fixed-width storage provides the intended portable ABI without forcing enum compiler flags onto applications or kernel dependencies. Status numbers and runtime configuration semantics remain unchanged.

**Validation:** Actual M0 package build failed the enum guard; native -fshort-enums test also failed status/poll layout assertions. After the fix all7native package tests pass and the seven-CPU installed-consumer matrix passes, including wrong-float-ABI rejection.

**References:** [Portable ABI contract](docs/architecture/portable-api.md); [C99 public widths](sdk/include/rtostwin/types.h); [A3 package validation](tests/cli/test_package.py).

## 61. build(sdk): isolate v1 and modern consumer lifecycle ABIs

Commit: `27b4e98d52ee`

**Intent and problem:** Preserve explicit legacy integration without allowing an application to accidentally combine incompatible lifecycle implementations.

**What changed:** Add the application-configured source-only RTOSTwin::compat_v1 archive and opt-in legacy hook ownership; test modern source consumption and CMake rejection of mixed targets.

**Design rationale and trade-offs:** The legacy implementation remains available with its real kernel/HAL/configuration dependencies and STM32 assumptions. It is not silently bundled into the portable archive. Matching source/installed target names simplify normal integration while an explicit interface tag rejects ABI mixing at configure time.

**Validation:** Native package suite7/7 passes: matching installed/source consumers run, mismatched generated capacities/fingerprint reject, fixed-width status survives short enums and mixed lifecycle targets reject before compilation. Seven Arm archive/install/consumer links pass and wrong-float-ABI consumption rejects.

**References:** [Build guide](docs/guides/building.md); [CMake compatible interface properties](https://cmake.org/cmake/help/latest/manual/cmake-buildsystem.7.html#compatible-interface-properties); [A3-1 plan](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md).

## 62. build(arm): verify seven installed SDK consumer targets

Commit: `e27ace901804`

**Intent and problem:** Turn Cortex-M compiler selections into reproducible archive/install/link checks with explicit negative ABI coverage.

**What changed:** Add seven named cross presets and a verification runner that installs each SDK, links an external consumer through paths with spaces and rejects a mismatched float ABI. Align source/archive consumer tests on the same32slot configuration.

**Design rationale and trade-offs:** A compiler accepting a CPU name is weaker evidence than an actual installed-package link. The runner records exact archive hashes and clearly marks hardware execution false. Source/archive configuration assertions prevent comparing different settings accidentally.

**Validation:** All7presets archive/install/consumerlink PASS and wrong-float-ABI configuration rejects. Native package suite7/7passes matching source/archive capacity and ABI cases; full Python124/124 passed before the final matching-capacity assertion, then the targeted7/7 rerun passed. Both reference firmware images rebuild after the ABI fix.

**References:** [Build matrix guide](docs/guides/building.md); [Pinned toolchain](dependencies.lock.json); [Verification runner](tools/verify_cross_builds.py).

## 63. ci(sdk): run package tests and pinned Arm consumer links

Commit: `5ba4b3db6ba7`

**Intent and problem:** Make CI exercise the actual portable package boundaries in addition to the relocated bridge/native baseline.

**What changed:** Run the full Python suite on host jobs and add a Linux Arm package job that verifies the official toolchain checksum before seven installed-consumer links.

**Design rationale and trade-offs:** Host mocks do not stand in for cross compilation. Explicit provisioning is isolated to CI setup; normal builds remain offline and the checksum is pinned to the dependency lock. Target links remain compile-only evidence.

**Validation:** Local Windows native/package and seven Arm installed-consumer checks pass; official Linux archive checksum was verified against published metadata. Workflow syntax/diff reviewed. Remote Linux/Windows CI has not executed because nothing was pushed.

**References:** [Dependency lock](dependencies.lock.json); [Local cross verification](tools/verify_cross_builds.py); [CI workflow](.github/workflows/ci.yml).

## 64. docs(cli): capture the requested source integration advisor

Commit: `29aa2c7d323a`

**Intent and problem:** Preserve the user request for CLI guidance on call placement and bottleneck investigation while the approved SDK work continues.

**What changed:** Record a proposed local read-only advisor, evidence-based file/line suggestions, runtime-measurement limits and the requirement that telemetry never waits on transport in normal RTOS work.

**Design rationale and trade-offs:** Static source clues can suggest where to measure but cannot prove runtime bottlenecks. Recording a separate extension prevents silently expanding the original22task completion claims or advertising unimplemented scanning. Firmware edits remain explicit and reviewable.

**Validation:** Documentation-only capture checked against the conversation; no new scanner command or runtime behavior is claimed.

**References:** [Source advisor request](docs/design/source-advisor-request.md); [Existing SDK plan](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md).

## 65. fix(build): remove wall-clock timestamps from SDK archives

Commit: `1d886aa00d07`

**Intent and problem:** Make repeated configured SDK builds produce the same archive content across fresh output directories.

**What changed:** Force deterministic GNU/LLVM archive creation/append and ranlib index modes within SDK target scope; add an installed-archive member-header timestamp regression.

**Design rationale and trade-offs:** Pinned Windows ar defaults embedded build time, which a real CLI offline repeat exposed. Fixing the SDK build rules gives source and CLI consumers the same behavior without a CLI-only workaround; application target rules remain untouched.

**Validation:** The native archive regression failed on a real wall-clock member timestamp before the fix. All8package tests now pass, including timestamp-free members and source/archive/ABI checks. CLI implementer independently verified identical archive/file identities across fresh plain/spaced outputs with the equivalent temporary flags; parent prerequisite replaces those flags. Graph refreshed.

**References:** [SDK build guide](docs/guides/building.md); [GNU ar deterministic mode](https://sourceware.org/binutils/docs/binutils/ar-cmdline.html); [Installed archive regression](tests/cli/test_package.py).

## 66. feat(recorder): publish bounded fixed-slot application events

Commit: `02a2b6ffddba`

**Intent and problem:** Record task/ordinary-IRQ application events without heap allocation, transport work or partial publication.

**What changed:** Add a fixed24byte logical ring, saved-mask protected publication, application event IDs, task/ISR APIs, filtering before timestamp work, saturating loss accounting and lifecycle reset. Wire the actual private SDK include root into build/repository checks.

**Design rationale and trade-offs:** Complete-slot copy precedes count publication; readers observe only committed slots. Full capacity rejects the newest event while preserving earlier records. Valid attempted records consume sequence even on FULL/unknown time so loss is visible; intentional filtering and stopped calls do not invent loss. The ring resets indices rather than clearing a large array while masked.

**Validation:** Initial recorder test could not compile because the interface was absent. Recorder and overflow cases now pass capacity16/17, field/ISR bytes, filter-before-clock, unknown time and saturation. All23CTest suites passed before splitting additional concurrency/randomized tests into their own commit. Source include checker was corrected for the configured modern private include root. Hardware duration and sanitizer execution remain separate gates.

**References:** [A4-1 plan](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md); [PRD7.3](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md); [Port locking contract](docs/architecture/ports.md).

## 67. test(recorder): exercise interrupt boundaries and queue wraparound

Commit: `912d1987d93d`

**Intent and problem:** Verify that nested ordinary IRQ recording cannot expose partial slots or alter the caller interrupt mask.

**What changed:** Add nine-boundary IRQ injection cases for both initially enabled and masked callers, plus a 10000 operation reference queue and explicit recorder/context/loss documentation.

**Design rationale and trade-offs:** Requests inside the protected region are deferred until restoration. Tests check complete correlated fields, ordered sequences/timestamps and preserved masks; randomized queue operations force repeated wraps and overflow without relying on implementation indices. No test is presented as physical interrupt timing or WCET evidence.

**Validation:** Three recorder suites pass, including 18 IRQ boundary/mask cases and the bounded reference model. All 23 native suites passed. The local MinGW compiler has no ASan/UBSan runtime libraries; supported sanitizer execution remains pending, not a passing mock.

**References:** [Recorder contract](docs/architecture/recorder.md); [Saved-mask port](docs/architecture/ports.md); [A4-1 verification plan](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md).

## 68. fix(audit): include the recorder source module in coverage

Commit: `40a42f851107`

**Intent and problem:** Keep allocation-source evidence current when the modern recorder module becomes active.

**What changed:** Add sdk/src/recording to explicit supported roots and extend the real source-selection fixture.

**Design rationale and trade-offs:** An audit of selected core/port roots must not silently omit the newly added recording path. Selection remains explicit and excludes tests, archives and third-party subtrees; a source pass still does not establish linked/runtime allocation behavior.

**Validation:** The extended fixture first failed because recorder.c was absent from the selection. After the fix it passes, and the real modern source audit covers 11 files with zero call-like allocation findings.

**References:** [Allocation evidence scopes](docs/guides/measurement.md); [Recorder source](sdk/src/recording/recorder.c).

## 69. test(recorder): run address and undefined-behavior sanitizers

Commit: `96bdc9b1c1a3`

**Intent and problem:** Validate recorder memory/undefined-behavior invariants with a real supported sanitizer toolchain.

**What changed:** Add an explicit Linux host recorder verification script, enforce LF for owned shell tools and wire the check into Linux CI. Record actual WSL results rather than leaving sanitizer execution as an unavailable Windows check.

**Design rationale and trade-offs:** The MinGW compiler lacks sanitizer runtimes, but the installed Ubuntu environment supplies GCC and ASan/UBSan. Direct explicit-source builds exercise the same recorder tests without requiring the older Linux CMake to configure the whole project. This remains host software evidence, not hardware timing.

**Validation:** Ubuntu 22.04 WSL, GCC 11.4.0: recorder, overflow/reference queue and preemption suites all PASS with -fsanitize=address,undefined and halt-on-error. Native CTest remains 23/23. Remote CI is configured but has not run.

**References:** [Sanitizer runner](tools/verify_recorder_sanitized.sh); [Recorder concurrency contract](docs/architecture/recorder.md).

## 70. feat(cli): validate strict versioned project configuration

Commit: `f1b566f8cd56`

**Intent and problem:** Give CLI commands one validated, versioned configuration instead of interpreting arbitrary settings independently.

**What changed:** Add the standard-library TOML model, explicit project/build/SDK/RTOS fields, supported CPU/ABI combinations and configuration-relative path resolution.

**Design rationale and trade-offs:** Reject unknown keys, booleans in integer fields and inconsistent selections early. Keep semantic configuration identity separate from machine-specific paths so relocations do not change the SDK identity.

**Validation:** Configuration positive/negative cases passed as part of the integrated 189-pass Python run; actual Arm fixtures were enabled.

**References:** [CLI configuration guide](docs/guides/cli.md); [Configuration implementation](host/cli/src/rtostwin_cli/config.py).

## 71. fix(cli): reject unavailable categories and empty source paths

Commit: `5acc3a715012`

**Intent and problem:** Prevent accepting configuration that promises categories the current recorder does not implement or resolves an empty source accidentally.

**What changed:** Validate supported categories/profile combinations and reject empty project source strings with a user-facing configuration error.

**Design rationale and trade-offs:** Failing before a build gives the user an actionable explanation and prevents a successful-looking package with unavailable features. Additional profiles/categories remain later plan tasks.

**Validation:** Unavailable-category and empty-source regressions passed in the integrated configuration suite.

**References:** [Configuration tests](tests/cli/test_config.py); [Implementation plan](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md).

## 72. feat(cli): verify SDK package identities and installed inputs

Commit: `91c64273d7b1`

**Intent and problem:** Make package identity and inspection depend on actual bytes and configuration rather than output-directory names.

**What changed:** Hash supported inputs, compiler/configuration identity and installed artifacts; write a versioned manifest and inspect expected package contents. Reject symlinked/escaping inputs before digest traversal.

**Design rationale and trade-offs:** Canonical semantic hashes allow repeated builds in plain and spaced paths to compare equal. SDK artifact identity is separate from firmware ELF identity; the manifest is provenance evidence, not a signature or hardware certification.

**Validation:** Manifest corruption, missing-file, identity and path-boundary cases passed. Canonical root repeated-build receipt records an identical SDK artifact ID.

**References:** [Manifest implementation](host/cli/src/rtostwin_cli/manifest.py); [Offline receipt](evidence/portable-sdk/builds/2026-11-09-a3-cli.json).

## 73. feat(cli): check pinned tools and kernel provenance

Commit: `8516642ce445`

**Intent and problem:** Report incompatible build tools or kernel sources before starting a package build.

**What changed:** Add offline doctor checks for the locked compiler/CMake/Ninja versions and actual FreeRTOS source/header/configuration provenance.

**Design rationale and trade-offs:** Inspect installed tools and local dependency inputs without downloading or silently substituting versions. A passing doctor establishes build prerequisites only.

**Validation:** Doctor negative cases passed; canonical root doctor passed with the pinned local Arm toolchain and build tools.

**References:** [Dependency lock](dependencies.lock.json); [Doctor implementation](host/cli/src/rtostwin_cli/doctor.py).

## 74. feat(cli): build configured SDK packages without shell evaluation

Commit: `674abbbfe92f`

**Intent and problem:** Turn validated configuration into a repeatable offline package build while protecting source inputs.

**What changed:** Invoke build tools with argument arrays, require a fresh output, install the SDK and preserve input/provenance hashes, NOTICE and explicitly unmeasured resource fields.

**Design rationale and trade-offs:** Avoid shell interpolation and silent reuse of a stale CMake cache. Compare source/dependency hashes before and after building to detect input changes during the build.

**Validation:** Build orchestration and failure cases passed. Two actual fresh Arm builds from canonical root, including spaced paths, produced the same inspected SDK identity.

**References:** [Build implementation](host/cli/src/rtostwin_cli/build.py); [Build receipt](evidence/portable-sdk/builds/2026-11-09-a3-cli.json).

## 75. feat(cli): expose validated package commands and offline installation

Commit: `43b92020ccaa`

**Intent and problem:** Provide an installable CLI for the package capabilities that are actually implemented.

**What changed:** Expose validate, doctor, build and inspect commands, Python entry points, pinned packaging metadata and offline installation instructions; ignore generated egg-info.

**Design rationale and trade-offs:** Runtime dependencies stay in the Python standard library. Future configure/generate/capture/decode/report commands are not advertised as working implementations.

**Validation:** Entrypoint and offline packaging tests passed. A dedicated external virtual environment installed the canonical source offline and exercised doctor/build/inspect.

**References:** [CLI guide](docs/guides/cli.md); [CLI package](host/cli/pyproject.toml).

## 76. fix(cli): reject output overlapping dependency inputs

Commit: `e342fd8af996`

**Intent and problem:** Close the review finding that output protection covered the SDK source but omitted RTOS dependency inputs.

**What changed:** Reject output equal to, inside or containing kernel, port and configuration roots before preflight execution or filesystem mutation.

**Design rationale and trade-offs:** All build inputs need the same preservation boundary. Checking both ancestor directions also prevents creating a package around an existing dependency tree.

**Validation:** Overlap regressions passed; fresh scoped review approved the correction. Root integration retained all existing personal and untracked files.

**References:** [Output boundary tests](tests/cli/test_build.py); [Build implementation](host/cli/src/rtostwin_cli/build.py).

## 77. fix(cli): verify Arm object build attributes

Commit: `85d7d341d60d`

**Intent and problem:** Close the review finding that an Arm machine tag alone did not establish the configured CPU and floating-point ABI.

**What changed:** Boundedly parse ELF32 AEABI attributes and Arm flags during package inspection and reject contradictory CPU/VFP selections.

**Design rationale and trade-offs:** Use actual object metadata rather than trusting manifest strings. Respect the limits of the encoding: M4/M7 share Armv7E-M attributes, and soft/softfp use the same base calling convention.

**Validation:** Attribute/ABI rejection tests and real objects for all seven CPU presets passed. Scoped review approved both CLI corrections; integrated Python result was 189 passed and one privileged directory-symlink skip.

**References:** [Manifest inspection](host/cli/src/rtostwin_cli/manifest.py); [Arm ABI specification](https://github.com/ARM-software/abi-aa/blob/main/addenda32/addenda32.rst).

## 78. docs(sdk): record CLI verification and runtime integration requirements

Commit: `3a991384bf8e`

**Intent and problem:** Make the reviewable progress report and commit ledger match the completed local CLI and recorder software work.

**What changed:** Record the eight integrated CLI commits individually, retain the canonical offline build receipt, update task/software evidence and preserve the runtime requirements raised by the user.

**Design rationale and trade-offs:** Separate software gates from physical evidence, and distinguish the requested future advisor from implemented commands. Historical P0 gate text remains a dated record of the original state.

**Validation:** CLI review corrections approved; canonical root repeat builds agree; Python 189 passed/one platform privilege skip, native 23/23, recorder ASan/UBSan 3/3. Documentation links checked by repository validation.

**References:** [Progress](docs/reports/portable-sdk-progress.md); [Runtime clarification](docs/design/runtime-integration-clarifications.md); [CLI receipt](evidence/portable-sdk/builds/2026-11-09-a3-cli.json).

## 79. docs(protocol): freeze v2 payload layouts and independent wire vectors

Commit: `5da04f6bd271`

**Intent and problem:** Establish one exact byte contract before implementing C serialization or Python decoding.

**What changed:** Define all seven frame types, object generations, build identities, clock contexts, bounded chunks, independent literal golden vectors and a v1 preservation digest receipt.

**Design rationale and trade-offs:** Small SESSION metadata fits the minimum frame while build IDs use chunked metadata. Per-record epoch tags prevent queued data being reinterpreted at a new frequency; evicted clock metadata is explicitly unknown. Complete bounded transactions replace maps atomically; replay is idempotent and conditional on service capacity.

**Validation:** Twelve independently authored vectors cover all types, CRC corruption and record wrap; the four-event frame is exactly 126 bytes. Standard CRC16/CRC32 check strings and repository preservation/link checks pass. No codec or hardware success is claimed by this commit.

**References:** [Wire specification](docs/protocol/v2.md); [Machine-readable layouts](protocol/v2/schema.json); [Independent vectors](protocol/v2/fixtures/golden.json); [Approved PRD](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md).

## 80. docs(protocol): bound completed transaction replay history

Commit: `363ff4853617`

**Intent and problem:** Resolve the memory cost of rejecting metadata transaction reuse across a long-running session.

**What changed:** Require strictly increasing nonwrapping transaction IDs for changed content and retain one completed high-water ID/digest per type/kind. Reject stale IDs before reassembly and prevent late older snapshots replacing newer ones.

**Design rationale and trade-offs:** Remembering every completed transaction would grow memory with session duration. Monotonic IDs bound host history while keeping latest replay idempotent and conflicting reuse detectable; exhaustion requires a fresh session. Wire layouts and golden bytes stay unchanged.

**Validation:** Specification, schema and freeze receipt agree; no codec behavior or hardware gate is claimed by this clarification. Host implementation task carries explicit stale/latest/conflict/late-completion tests.

**References:** [Transaction contract](docs/protocol/v2.md); [Machine-readable schema](protocol/v2/schema.json).

## 81. feat(protocol): serialize bounded v2 frames and event payloads

Commit: `07b5ffa529af`

**Intent and problem:** Implement the frozen v2 producer bytes without native-structure transmission or allocation.

**What changed:** Add explicit little-endian SESSION, BUILD, EVENTS, LOSS and chunk payload writers plus the seven-type envelope/CRC framer. Add native boundary checks and compare actual C output to independent frozen vectors.

**Design rationale and trade-offs:** Every length is checked before arithmetic/copying. Aliased payload framing uses memmove so future producer code can build directly in owned frame storage. Recording remains separate from encoding and transport work; future HEALTH/TRIGGER/PANIC producers can use the fixed envelope/chunk contract.

**Validation:** The initial protocol test could not build because the new module/interface did not exist. After implementation all 15 independent C-vector comparisons pass; native CTest 24/24, full Python 204 passed/one platform privilege skip, WSL GCC ASan/UBSan protocol test PASS, repository checks pass.

**References:** [Frozen v2 contract](docs/protocol/v2.md); [Independent vectors](protocol/v2/fixtures/golden.json); [C encoder tests](tests/cli/test_v2_c_encoder.py).

## 82. fix(audit): cover active v2 protocol sources

Commit: `2b1309c3f7bb`

**Intent and problem:** Keep the explicit source allocation audit complete when v2 serialization becomes active.

**What changed:** Add the protocol module to supported modern roots and extend the selection fixture without recursively including tests or third-party subtrees.

**Design rationale and trade-offs:** A zero-finding audit is useful only when its declared source scope includes newly compiled modules. Linked/runtime allocation behavior remains a separate evidence category.

**Validation:** Coverage fixture failed when protocol sources were omitted, then passed after the root update. All 26 resource tests pass including the real Arm fixture; the current source-only audit reports no call-like allocation findings. Full Python was 204 passed/one skip immediately before this scoped audit correction.

**References:** [Audit scopes](docs/guides/measurement.md); [Allocation auditor](tools/audit_allocations.py).

## 83. fix(recorder): preserve clock epochs for queued records

Commit: `e2623f13e360`

**Intent and problem:** Prevent records acquired before a clock change from being decoded using a later frequency.

**What changed:** Store a private epoch tag beside each fixed logical slot, retain the latest two clock contexts and expose the last attempted record sequence for loss reporting. Add queued frequency-change/eviction/reset coverage and include it in the real sanitizer runner.

**Design rationale and trade-offs:** Logical events remain exactly 24 bytes. The additional 4 bytes per slot and 24-byte context cache are explicit resource costs; evicted frequencies become unknown. Recording still publishes fixed-size data under the saved-mask lock and performs no transport work.

**Validation:** The new regression initially failed to compile because the required epoch interfaces were absent. Native CTest 25/25, full Python 204 passed/one Windows privilege skip, all four WSL ASan/UBSan recorder suites and repository checks pass. Raw old ticks/epochs survive two frequency changes without relabeling.

**References:** [Queued clock-context contract](docs/protocol/v2.md); [Recorder storage](docs/architecture/recorder.md); [Epoch regression](tests/unit/test_record_epochs.c).

## 84. refactor(transport): build frames outside interrupt-masked sections

Commit: `3cdc5c6491a2`

**Intent and problem:** Provide owned static frame construction without encoding, CRC or frame-length copying while interrupts are masked.

**What changed:** Add explicit BUILDING reservation/commit/abort transitions to the two fixed slots. Preserve the queue API through an unmasked copy and retain immutable READY/IN_FLIGHT ownership. Reject reinitialization while construction owns storage.

**Design rationale and trade-offs:** Small saved-mask transitions publish ownership; a single serialized task consumer builds bytes with interrupts enabled before READY publication. This follows the frozen ownership contract and avoids a third frame-sized stack/static buffer.

**Validation:** New builder test initially failed for absent interfaces, then passed reservation, abort, double-reservation, invalid commit, in-flight immutability and second-slot ordering. All 26 native suites pass; full Python 204 passed/one Windows privilege skip. Repository and previous ownership regressions remain green.

**References:** [Wire ownership contract](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md); [Builder regression](tests/unit/test_frame_builder.c); [Transfer state machine](sdk/src/core/transfer.c).

## 85. feat(host): decode v2 frames and reassemble metadata

Commit: `7ce57f8bf932`

**Intent and problem:** Decode the frozen v2 lane without allowing malformed frames or partial metadata to look current.

**What changed:** Add bounded incremental envelope/CRC parsing with ordered diagnostics, seven-type semantic validation, atomic chunk reassembly, session/reset/epoch state and explicit unknown identities.

**Design rationale and trade-offs:** Enforce frame/body/chunk/transaction limits before retaining data. Rescan only rejected candidates, preserve sync inside valid payloads, and bound completed history per transaction lane. The separate v1 reader remains untouched.

**Validation:** Literal-vector splits, coalescing, corruption, truncation, reordering, timeouts and bounded random-input cases passed. Initial task review identified state-validity gaps, corrected by the later focused host commits; no final-gate claim is attached to this first implementation commit.

**References:** [Wire contract](docs/protocol/v2.md); [Decoder](host/cli/src/rtostwin_cli/wire.py); [Host recovery tests](tests/cli/test_state.py).

## 86. fix(host): restore intervals after a fresh anchor

Commit: `ac80b98a84c2`

**Intent and problem:** Allow healthy data to recover from explicit unknown state instead of suppressing every future interval.

**What changed:** Establish a fresh event anchor after a complete baseline and valid clock, restore continuity only on successive records, and suppress the first health CPU interval after a break.

**Design rationale and trade-offs:** Loss invalidation must prevent crossing the missing interval while still permitting later evidence to become useful. This tracks continuity only; event scheduling/utilization inference is a later task.

**Validation:** A healthy-recovery regression failed when intervals never became current, then passed. Host-only replay remains distinct from the later actual C producer service test.

**References:** [Recovery contract](docs/protocol/v2.md); [State tests](tests/cli/test_state.py).

## 87. fix(host): preserve session identity and interval validity

Commit: `8cf822700779`

**Intent and problem:** Correct the four independent review findings that could expose incompatible or misleading host state.

**What changed:** Latch incompatible same-session BUILD identities, validate SESSION candidates before committing, invalidate on changed/lost clock context, and check referenced object kinds/generations before making intervals current.

**Design rationale and trade-offs:** A rejected candidate must preserve accepted metadata, while its diagnostic can invalidate derived intervals. Replaying an old/new BUILD cannot evade a session identity break. Missing object references remain raw evidence with unknown interpretation.

**Validation:** Each of four repro groups failed before its correction and passed afterward; focused host suite 21/21 and full child Python 209 passed/two environment skips. Scoped re-review marked all four findings addressed with zero new issues. Parent integration and actual producer tests provide additional gates.

**References:** [Atomic state application](host/cli/src/rtostwin_cli/state.py); [Host regressions](tests/cli/test_state.py); [Frozen protocol](docs/protocol/v2.md).

## 88. feat(protocol): queue epoch-aware events and periodic metadata replay

Commit: `41080f959ca4`

**Intent and problem:** Produce recoverable v2 streams using owned static frames while preserving recorder and clock identity under backpressure.

**What changed:** Add one-frame preparation for startup/one-second SESSION, BUILD and complete bare-metal map replay, application-supplied build/session identities, same-epoch event batching and coalesced loss reports. Consume records only after READY commit; expose no backend wait or public poll implementation yet.

**Design rationale and trade-offs:** Build directly in reserved slots to avoid a third frame buffer. IDs freeze after first publication, all-zero provided IDs reject atomically, and events retain original clock context. Limit LOSS to one report per replay cycle so continuous overflow cannot starve draining; record gaps remain immediately visible.

**Validation:** Native metadata regression first failed for absent interfaces. Later overload regression caught LOSS starvation and a zero-ID regression caught inconsistent capability metadata; both now pass. All 27 native suites and full Python 238 passed/one Windows privilege skip; actual C-to-Python replay passes at frame54/128. Six WSL ASan/UBSan suites pass, including metadata/epoch/builder cases. Physical timing/throughput are unmeasured.

**References:** [Producer contract](docs/architecture/protocol-producer.md); [Wire specification](docs/protocol/v2.md); [Metadata regression](tests/unit/test_metadata.c).

## 89. test(protocol): verify producer replay and visible overload end to end

Commit: `5541a6895e55`

**Intent and problem:** Validate actual C producer output through Python recovery under an explicit transport service model.

**What changed:** Add a deterministic 921600-baud/8N1 completion model with a 1 MHz clock and 2 ms service calls, test 54/128-byte frames, late joins, missing chunks, whole-stream continuity and overload loss. Add randomized C capacity/canary checks and include protocol tests in Linux sanitizers.

**Design rationale and trade-offs:** Fixtures alone cannot prove that firmware scheduling emits a recoverable stream. The smallest frame intentionally cannot carry the declared event rate; tests require counted loss and continued event progress, while the 128-byte model must avoid record gaps. Hardware budgets remain separate.

**Validation:** All 28 cross-language/vector integration cases pass; latest full suite 238 passed/one Windows privilege skip and native 27/27. The newly added overload test first exposed LOSS starvation, fixed in the producer commit, then passed. Frozen v1/v2 digests match. Bounded native frame canaries exercise 1000 deterministic capacity/payload pairs.

**References:** [Service model](tests/integration/stream_producer.c); [Recovery tests](tests/integration/test_v2_recovery.py); [Producer limits](docs/architecture/protocol-producer.md).

## 90. fix(protocol): recover clock context after frame loss

Commit: `3b24e61020d6`

**Intent and problem:** Prevent a failed or corrupted epoch-changing SESSION from leaving later events interpreted at an old frequency.

**What changed:** Add a coalescing transfer-failure notification independent of saturated counters, request prompt SESSION reannouncement and distrust host clock context after frame gaps/diagnostics. Test failed async SESSION with dependent EVENTS already READY and corruption of the next replay.

**Design rationale and trade-offs:** READY ownership is not receiver acknowledgment. Already queued bytes must remain immutable, so the receiver must independently treat uncertain clock context as unknown until a valid SESSION returns. Periodic replay repairs receiver-only corruption without changing wire bytes.

**Validation:** Native sender and host gap/CRC repros failed against prior code, then passed. Actual C-to-Python failed/corrupted SESSION recovery passes. Scoped review approved; integrated root Python241passed/one platform skip, native27/27, seven Arm consumer links and seven WSL sanitizer suites pass.

**References:** [Producer recovery](docs/architecture/protocol-producer.md); [End-to-end regression](tests/integration/test_v2_recovery.py); [Frozen wire contract](docs/protocol/v2.md).

## 91. fix(cli): discard untrusted interval anchors

Commit: `21682e85422a`

**Intent and problem:** Keep raw events received under uncertain context from becoming an interval anchor after metadata recovers.

**What changed:** Prevent untrusted events establishing sequence/timestamp anchors and add a same-context SESSION recovery regression.

**Design rationale and trade-offs:** Restoring context must start a fresh interval; a later good SESSION cannot retroactively make an earlier untrusted timestamp safe.

**Validation:** The new regression first formed a current interval on the first post-replay event and failed. Full Python241passed/one skip after the fix; scoped addon review found no remaining gap, and parent integrated verification passed.

**References:** [Host state](host/cli/src/rtostwin_cli/state.py); [Anchor regression](tests/cli/test_state.py).

## 92. docs(protocol): record verified codec and replay software gate

Commit: `7d7a51eddcc4`

**Intent and problem:** Record the completed local A4-2 software evidence and leave physical and downstream gates explicit.

**What changed:** Update the progress report, retain deterministic model/cross-build evidence and document sender/receiver context-trust recovery. Record each integrated recovery commit in the ledger.

**Design rationale and trade-offs:** The 54-byte service model deliberately overloads at1000events/s while128bytes remains gap-free. Reporting both makes capacity limits reviewable. Software simulation, compiler links and sanitizers do not establish MCU timing or UART hardware conformance.

**Validation:** Integrated Python241passed/one Windows privilege skip; native27/27; seven actual Arm archive/install/consumer links; seven WSL ASan/UBSan suites; frozen v1/v2 digest checks and394path/262immutable preservation checks pass. Model late-join maxima were0.9999s at both frame capacities. Both reference images also compile/link; hardware not executed.

**References:** [Protocol evidence](evidence/portable-sdk/builds/2026-11-09-a4-protocol.json); [Progress](docs/reports/portable-sdk-progress.md); [Producer contract](docs/architecture/protocol-producer.md).

## 93. feat(sdk): expose bounded nonblocking application polling

Commit: `4fdcdfa0f27c`

**Intent and problem:** Provide the public application-driven drain API without creating a mandatory RTOS task or waiting for transport completion.

**What changed:** Add one-frame polling with record-budget and accepted-byte reporting, a reentrant service guard, safe stopped READY draining and lifecycle protection. Route the actual UART service model through the public API and verify C++ linkage.

**Design rationale and trade-offs:** Processed records enter owned READY storage and may differ from the bytes accepted this call. Separating those counts makes BUSY/backpressure truthful. Short saved-mask guards protect transitions; encoding/backend execution remains unmasked, and overlapping polls return instead of blocking.

**Validation:** Initial poll regression failed because the public API was absent. All28native suites pass, including zero budget, record limit, unchanged BUSY retries, inline completion, reentrant calls/lifecycle and stopped draining. Full Python241passed/one Windows privilege skip; actual public-API recovery model14/14passes. Eight actual WSL ASan/UBSan suites pass. Worker/health/profile completion is not claimed.

**References:** [Polling guide](docs/guides/polling.md); [Public API contract](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md); [Poll regression](tests/unit/test_poll.c).

## 94. fix(sdk): preserve transport not-ready status

Commit: `43a9f54ddf52`

**Intent and problem:** Keep a legal backend rejection distinct from an idle queue in the public poll result.

**What changed:** Report internally whether a send attempt occurred, preserve backend NOT_READY with zero submitted bytes and add first/repeated rejection plus exact retry coverage.

**Design rationale and trade-offs:** The same status value can describe an empty queue or an unavailable backend; caller-visible success cannot replace a real refusal. An explicit attempted flag preserves that distinction without changing public status numbers or wire bytes.

**Validation:** New rejection regression first failed against prior behavior and then passed; full child Python241passed/one skip, native28/28, legacy11/11, bridge79 and repository checks passed. Scoped re-review approved the Important correction; minor stop-comment wording is deferred.

**References:** [Polling guide](docs/guides/polling.md); [Poll regression](tests/unit/test_poll.c); [Transfer contract](sdk/include/rtostwin/port.h).

## 95. feat(sdk): add argument-eliding event instrumentation

Commit: `994df76518f1`

**Intent and problem:** Let a translation unit omit instrumentation without evaluating any event argument or changing direct C call semantics.

**What changed:** Add RTOSTWIN_EVENT and an explicit instrumentation-disable switch; test all three side-effecting arguments and otherwise undefined expressions being elided, plus enabled single evaluation and ordinary direct-call evaluation.

**Design rationale and trade-offs:** The C preprocessor removes disabled instrumentation before expression evaluation. Ordinary function calls keep the language rules. This is a reusable instrumentation foundation; whole-library disabled/health/trace/flight profile selectors remain separate work.

**Validation:** The native test initially could not compile because the macro was absent. All29native suites pass, including enabled/disabled expression behavior and the C++ API smoke. Full Python245passed/one Windows privilege skip, with real Arm resource consumers enabled, and repository preservation/link checks passed.

**References:** [Profile foundation](docs/guides/profiles.md); [Argument evaluation regression](tests/unit/test_disabled.c); [PRD profile contract](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md).

## 96. test(profiles): measure disabled macros and minimal linked consumers

Commit: `382200775a7f`

**Intent and problem:** Make argument-elision and the initial minimal resource limits observable in actual linked Arm images.

**What changed:** Add baseline, macro-disabled and minimal consumer fixtures plus a reproducible verifier for M0+/M4. Measure real ELF sections/maps/library increments, check source stability, preserve input/compiler provenance and fail explicit flash/static-RAM budgets.

**Design rationale and trade-offs:** Selected object sizes cannot account for shared runtime code or linker padding. Comparing complete linked images establishes the compiled resource difference. Runtime stack, RTOS storage, allocation interposition and hardware costs remain separately unmeasured. Full profile selectors and bundles are still subsequent work.

**Validation:** Real images show zero SDK code/storage/symbols for macro-disabled consumers. Minimal M0+ flash5360B/static968B and M4flash4900B/static968B satisfy this synthetic fixture limits. A budget regression failed when no rejection occurred, then passed for both flash and RAM. FullPython245passed/one skip before final provenance fields, targeted4/4after; native29/29 and repository checks pass.

**References:** [Profile guide](docs/guides/profiles.md); [Reproducible verifier](tools/verify_profiles.py); [Consumer sources](tests/integration/profiles/consumer.c); [ELF accounting](tools/measure_resources.py).

## 97. feat(audit): separate compiler stack estimates from measured stack

Commit: `741bb9304b2a`

**Intent and problem:** Expose compiler frame information for optimization without presenting it as runtime stack proof.

**What changed:** Collect GCC stack-usage files for linked profile symbols, reject ambiguous/negative data and retain qualifier/byte counts separately from unmeasured caller-stack fields. Disable LTO for this controlled fixture and add the linked budget verifier to Arm CI.

**Design rationale and trade-offs:** A per-function compiler frame excludes callees, library/interrupt work and context frames. Keeping the categories separate prevents a small local estimate from incorrectly passing the 256-byte measured stack requirement.

**Validation:** The new real-image test first failed because compiler_frames was absent. Allfiveprofile tests now pass, including linked frame presence, zero SDK bytes and both explicit budget failures. Full Python246passed/one Windows privilege skip, native29/29 and repository checks pass. Remote CI is configured, not executed.

**References:** [Compiler/report separation](docs/guides/profiles.md); [Verifier](tools/verify_profiles.py); [Actual frame regression](tests/cli/test_profiles.py); [Release stack requirement](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md).

## 98. fix(protocol): preserve scheduler schema bytes on checkout

Commit: `fe5fcceeb785`

**Intent and problem:** Keep the independently frozen scheduler-schema digest valid in fresh Windows checkouts and task integration.

**What changed:** Apply the LF checkout policy to all active v2 protocol documents and restore the schema2 document to its existing frozen LF bytes. Protocol content, wire vectors and stored expected digests stay unchanged.

**Design rationale and trade-offs:** The isolated original file retained LF after authoring, but cherry-pick applied normal Windows CRLF conversion because the original policy matched only v2.md. The raw-byte regression exposed this integration gap; an explicit v2 document pattern makes the receipt portable while preserving historical v1 attributes.

**Validation:** Integrated full suite initially reported261passed/1failed/1skip solely on the schema2 raw digest. The corrected raw bytes match the receipt. The first focused pytest command failed during CLI import collection; the following standalone-test commit records its fix and actual green result. The394path/262immutable/77link checks and native integrated31/31 passed; full combined rerun follows.

**References:** [Schema2 freeze](protocol/v2/fixtures/freeze.json); [Checkout policy](.gitattributes); [Scheduler schema](docs/protocol/v2-record-schema-2.md).

## 99. test(host): make schedule checks independently runnable

Commit: `f564e0cfaa45`

**Intent and problem:** Make the documented focused schedule test command work on a clean source checkout without depending on test collection order.

**What changed:** Resolve the local CLI source root explicitly before importing schedule/wire helpers and correct the prior checkout-entry validation wording.

**Design rationale and trade-offs:** The full suite happened to add the CLI path through other test modules. A targeted command must establish its own source import path. This changes test setup only; runtime and frozen wire bytes remain unchanged.

**Validation:** The initial focused command failed with ModuleNotFoundError. After setup correction all9standalone schedule/schema tests pass, and an independent raw SHA comparison confirms every schema2 receipt entry. Native integration31/31 had passed; full combined rerun is required after the corrected checkout.

**References:** [Standalone schedule tests](tests/integration/test_schedule_reconstruction.py); [Frozen schema2 receipt](protocol/v2/fixtures/freeze.json).

## 100. docs(protocol): freeze scheduler record schema 2

Commit: `de18dafc53f9`

**Intent and problem:** Represent observed blocked and ready transitions without guessing them from a task switch.

**What changed:** Freeze a versioned record catalog, schema-2 description, literal vector and digest receipt before implementing its codecs. Add TASK_BLOCKED and TASK_READY with object ID and generation.

**Design rationale and trade-offs:** The original schema-1 catalog has no such records. A separate record-schema version preserves every schema-1 byte and keeps older hosts from silently assigning unsupported meanings. Applications need a schema-2-aware host for these events.

**Validation:** Independent literal bytes and freeze hashes are exercised by later C/Python tests; schema 1 remains supported and rejects the new IDs. Windows checkout policy was corrected separately after integration.

**References:** [Schema-2 contract](docs/protocol/v2-record-schema-2.md); [Frozen vectors](protocol/v2/fixtures/schema2-golden.json).

## 101. feat(sdk): record nested ordinary ISR events

Commit: `e37dbc0f12b8`

**Intent and problem:** Record interrupt nesting with stable identity and explicit enter/exit observations.

**What changed:** Add ordinary-ISR enter/exit APIs, a fixed 32-entry identity stack and category-gated recording through existing bounded slots.

**Design rationale and trade-offs:** A fixed stack bounds memory and work. Ordinary maskable interrupts use the existing saved-mask lock; NMI and fault collection require the separate panic path. No task, heap, formatting or transport call enters the hook.

**Validation:** The missing API first failed the new native test compilation. Nested event order, identity and literal payload tests then passed in the all-category build; final integrated default/all-category suites passed 31/35.

**References:** [Event API](sdk/include/rtostwin/events.h); [Recorder](sdk/src/recording/recorder.c).

## 102. fix(sdk): unwind ISR nesting after depth overflow

Commit: `45f8aaa96920`

**Intent and problem:** Keep later interrupt exits paired after the fixed nesting stack fills.

**What changed:** Track omitted depth independently, count omitted observations as loss and fail closed if the overflow counter saturates.

**Design rationale and trade-offs:** Discarding only an overflowing enter would let its exit pop a valid older identity. Bounded omission tracking preserves the remaining stack and makes missing evidence explicit. Saturation requires reinitialization instead of inventing a pairing.

**Validation:** The overflow/unwind regression failed before the fix and passed afterward. Native all-category tests cover recovery to the original nesting level.

**References:** [Recorder nesting](sdk/src/recording/recorder.c); [Event contract](sdk/include/rtostwin/events.h).

## 103. feat(host): validate versioned scheduler event schema

Commit: `f3b2cabafe60`

**Intent and problem:** Make the host distinguish supported scheduler records from malformed or incompatible observations.

**What changed:** Decode schema-2 blocked/ready IDs, require matching BUILD/EVENTS schema and retain strict schema-1 validation.

**Design rationale and trade-offs:** A valid CRC only proves byte integrity. Catalog and schema agreement must precede state changes so a new record cannot quietly corrupt a schedule reconstructed under an older contract.

**Validation:** The literal schema-2 vector was initially rejected. Schema/catalog and mismatched BUILD regressions pass after implementation; schema-1 vectors remain unchanged.

**References:** [Versioned schema](docs/protocol/v2-record-schema-2.md); [Schedule integration tests](tests/integration/test_schedule_reconstruction.py).

## 104. feat(protocol): encode scheduler record schema 2

Commit: `f82f4aaef28d`

**Intent and problem:** Emit the approved scheduler records while retaining the established frame envelope and schema-1 helpers.

**What changed:** Add explicit record-schema encoding and choose schema 2 for scheduler-enabled BUILD/EVENTS output.

**Design rationale and trade-offs:** Versioning the record catalog avoids changing the 24-byte slot or v2 frame header. The selected schema is published in BUILD so a host can reject incompatible data before using it.

**Validation:** The explicit-schema helper initially failed compilation. The C encoder then matched the independent literal payload and rejected new IDs in schema 1. Combined C-to-host tests and frozen digest checks pass.

**References:** [Schema-2 vector](protocol/v2/fixtures/schema2-golden.json); [Encoder](sdk/src/protocol/v2_encoder.c).

## 105. feat(freertos): add bounded object identity slots

Commit: `96b5788f5515`

**Intent and problem:** Give task and queue lifetimes stable identities without searching kernel objects in a recording hook.

**What changed:** Add a 32-slot indexed registry, free list, object kind checks and monotonic identity/generation bookkeeping.

**Design rationale and trade-offs:** An indexed token makes hot-path lookup constant work and avoids allocation or name copying. Capacity exhaustion is explicit; a reused kernel address does not become the same historical object.

**Validation:** The initial registry test failed to configure because the implementation was absent. Native capacity, reuse, stale-token and kind tests passed after implementation. Arm object storage was measured as 512 bytes plus scalar bookkeeping, not a whole-application RAM claim.

**References:** [Registry](sdk/adapters/freertos/src/objects.c); [Registry tests](tests/unit/test_freertos_objects.c).

## 106. feat(protocol): snapshot bounded object map replay

Commit: `6dc69339e604`

**Intent and problem:** Publish a coherent object dictionary even when creation/deletion overlaps metadata service.

**What changed:** Add an optional map provider, bounded snapshots, version checks, immutable chunk replay and increasing transaction IDs.

**Design rationale and trade-offs:** Holding the interrupt mask over an entire map copy would make hook latency depend on dictionary size. Copying each entry under a short lock and verifying the version yields either a coherent snapshot or BUSY for a later attempt. Two buffers exist only in dictionary-enabled builds.

**Validation:** Provider and mutation tests pass, including unchanged replay bodies and bounded retry after topology changes. The default application-only build excludes the 386-byte optional map buffers.

**References:** [Map provider tests](tests/unit/test_object_map_provider.c); [Metadata service](sdk/src/protocol/metadata.c).

## 107. feat(freertos): attach bounded dictionary provider

Commit: `e9b980461a9a`

**Intent and problem:** Connect the optional kernel registry to core metadata without requiring it for bare-metal applications.

**What changed:** Install the FreeRTOS map provider during adapter attachment and reset its session state under the existing lifecycle contract.

**Design rationale and trade-offs:** The core consumes a provider interface rather than FreeRTOS internals. A bare-metal build keeps its empty map and avoids registry dependencies; a kernel build can replay known identities atomically.

**Validation:** Native adapter/registry/map tests pass. Later actual C-to-host replay verifies a nonempty map and referenced events together; hardware execution is not claimed.

**References:** [Adapter](sdk/adapters/freertos/src/adapter.c); [FreeRTOS guide](docs/guides/freertos-integration.md).

## 108. fix(freertos): reject stale tokens across sessions

Commit: `012a49580c12`

**Intent and problem:** Prevent a live kernel object carrying an old trace field from aliasing a newly registered object after SDK reinitialization.

**What changed:** Retain slot token generations across init, retire exhausted slots and provide an explicit cold rebind path for existing objects.

**Design rationale and trade-offs:** Resetting all generations made identical slot values valid again in a new session. Retained generations reject stale values. Existing live objects must be rebound exactly once under application control before recording starts.

**Validation:** The cross-session regression first observed equal tokens and failed. Reuse, reset, retirement and stale lookup tests pass after the correction.

**References:** [Token lifetime](sdk/adapters/freertos/src/objects.c); [Integration ownership](docs/guides/freertos-integration.md).

## 109. feat(host): reconstruct observed scheduler intervals

Commit: `42dd8d2e4534`

**Intent and problem:** Turn supported task and interrupt observations into a bounded schedule with explicit gaps.

**What changed:** Add bounded run/ready/blocked and nested IRQ intervals, fresh-anchor recovery and invalidation on loss, clock/context/map changes or invalid references.

**Design rationale and trade-offs:** A switch can prove execution changed but cannot prove why a task stopped running. Blocked/ready intervals require their own observations. Bounded history prevents long captures growing host state without limit; unknown periods remain visible.

**Validation:** Literal schema-2 tests exercise run, blocked, ready, nested IRQ and IRQ-origin readiness. Tests verify no blocked interval is fabricated from switches alone. Integrated Python suite passed after checkout/import corrections.

**References:** [Schedule reconstruction](host/cli/src/rtostwin_cli/schedule.py); [Schedule regressions](tests/integration/test_schedule_reconstruction.py).

## 110. fix(host): label unnamed dictionary objects unknown

Commit: `309931fcb494`

**Intent and problem:** Keep missing object names distinguishable from observed names.

**What changed:** Render unnamed registered identities with an explicit unknown label rather than an invented task or queue name.

**Design rationale and trade-offs:** The fixed registry deliberately does not copy names in hooks. Identity remains usable without a name, but the display must preserve that uncertainty.

**Validation:** Host schedule/map assertions pass for empty-name entries and retain object identity and generation.

**References:** [Schedule tests](tests/integration/test_schedule_reconstruction.py); [Registry limitations](docs/guides/freertos-integration.md).

## 111. test(host): verify schedule invalidation on loss

Commit: `070cc3dd2df4`

**Intent and problem:** Prevent plausible intervals from surviving missing frames or discontinuous context.

**What changed:** Add integration regressions that establish intervals, inject loss/context changes and require fresh observations before recovery.

**Design rationale and trade-offs:** A parser can recover framing before it has enough evidence to recover timing. These tests keep those two states separate and protect later reporting from presenting unsupported durations.

**Validation:** The schedule integration suite passes loss invalidation, nested IRQ readiness and fresh-anchor recovery cases. It uses deterministic observations, not live scheduler timing.

**References:** [Loss regressions](tests/integration/test_schedule_reconstruction.py); [v2 recovery contract](docs/protocol/v2.md).

## 112. feat(freertos): connect opt-in scheduler and resource hooks

Commit: `69738bf4fb0d`

**Intent and problem:** Connect the supported kernel transition sites to bounded SDK events with explicit ownership and unsupported cases.

**What changed:** Add application-composed trace helpers for task lifetime/switch/block/ready, ordinary queues and nonrecursive mutexes; initialize trace fields safely; add cold rebind and exhaustion tests; document supported families.

**Design rationale and trade-offs:** Pinned FreeRTOS 11.1.0 separates uxTaskNumber from uxTCBNumber, and queue trace fields can be uninitialized at creation. Explicit macro composition reserves the correct fields without taking over unrelated hooks. Proven transition sites are supported; recursive mutexes, semaphores, queue sets and unlisted blocking families remain unavailable.

**Validation:** Literal hook tests, initial mutex-give suppression, ID/transaction exhaustion and actual pinned tasks.c/queue.c compile checks pass. Standalone F401 app-only/all-category images link after the later include-path correction. No board has executed the hooks.

**References:** [Hook bindings](sdk/adapters/freertos/include/rtostwin_freertos_trace.h); [Supported integration](docs/guides/freertos-integration.md); [Pinned kernel compile tests](tests/integration/test_freertos_kernel_compile.py).

## 113. test(protocol): verify schema 2 freeze receipt

Commit: `cd4d222d296e`

**Intent and problem:** Detect accidental changes to the independently frozen scheduler contract and vectors.

**What changed:** Add raw SHA checks for the schema-2 description and fixtures and deterministic source-line-ending handling.

**Design rationale and trade-offs:** Byte receipts are useful only when normal checkouts reproduce the same bytes. The isolated check passed, then root integration exposed the narrower document attribute rule; that issue is fixed in the separate checkout commit already recorded above.

**Validation:** Original schema-1 receipt remains unchanged. Final integrated raw digest checks pass for every schema-2 receipt entry after the LF policy correction.

**References:** [Freeze receipt](protocol/v2/fixtures/freeze.json); [Checkout correction](.gitattributes).

## 114. test(freertos): replay hook events through host

Commit: `0b1243312e57`

**Intent and problem:** Verify that real producer bytes, object maps and host scheduling agree across language boundaries.

**What changed:** Compile a C hook/event stream producer, capture its nonempty dictionary and scheduler frames, decode them in Python and assert reconstructed identities and intervals.

**Design rationale and trade-offs:** Independent unit tests can each accept a different interpretation. The combined fixture crosses the actual C encoder, metadata provider, host decoder and state machine, while remaining deterministic and runnable without hardware.

**Validation:** The C-to-host fixture passes with schema-2 BUILD/EVENTS and a nonempty task/queue map. It is a synthetic execution of SDK hooks, not a running FreeRTOS scheduler or UART capture.

**References:** [C producer](tests/integration/freertos_event_stream.c); [Host integration](tests/integration/test_schedule_reconstruction.py).

## 115. fix(protocol): advertise dictionary only when provided

Commit: `8b6fc753a1df`

**Intent and problem:** Make SESSION capabilities reflect an installed dictionary provider.

**What changed:** Clear the dictionary capability for default empty-map bare-metal sessions and set it only when the provider is attached.

**Design rationale and trade-offs:** An empty compatibility map is valid framing but does not establish task dictionary support. Capability bits must describe actual available behavior so host and CLI decisions remain trustworthy.

**Validation:** The new default-session capability assertion failed before the fix. Both provider-present and provider-absent tests then passed.

**References:** [Metadata capability](sdk/src/protocol/metadata.c); [v2 SESSION contract](docs/protocol/v2.md).

## 116. fix(host): preserve ready anchor on list reordering

Commit: `fedabe74bbbd`

**Intent and problem:** Keep ready-wait duration correct when FreeRTOS priority inheritance moves an already-ready task within a ready list.

**What changed:** Make duplicate READY idempotent for already-ready tasks and preserve the original timestamp anchor.

**Design rationale and trade-offs:** Pinned xTaskPriorityInherit can invoke the ready-list trace site without a new transition into ready state. Resetting the anchor would understate the observed wait. The fix uses existing state rather than assuming each hook means a fresh state change.

**Validation:** The review regression failed with a 15–20 interval instead of 10–20 before the fix. All9 schedule tests passed afterward; scoped re-review marked the Important finding addressed.

**References:** [Ready anchor regression](tests/integration/test_schedule_reconstruction.py); [Schedule state](host/cli/src/rtostwin_cli/schedule.py).

## 117. fix(freertos): compile out disabled trace categories

Commit: `41569f11bd25`

**Intent and problem:** Ensure application-only builds do not keep registry storage, mutate kernel trace fields or query the kernel through disabled bindings.

**What changed:** Gate trace helpers and registry sources by compiled categories, preserve task identities required by synchronization-only builds and fix standalone adapter private include resolution.

**Design rationale and trade-offs:** Linker garbage collection is not enough to establish compile-out. Source and helper guards remove unwanted dependencies even without collection. Resolving private includes relative to the adapter makes the same code usable from a standalone example project.

**Validation:** The app-only regression initially observed changed trace fields. It now proves no field mutation, registry call, kernel query or registry symbol; standalone objects are also checked. Actual tasks.c/queue.c compile for masks1/2/8/31, and F401 app-only/full images link. Scoped review approved both Important corrections.

**References:** [Category compile checks](tests/integration/test_freertos_kernel_compile.py); [Adapter build](sdk/adapters/freertos/CMakeLists.txt); [Ownership guide](docs/guides/freertos-integration.md).

## 118. fix(sdk): verify linked minimal storage composition

Commit: `6a6336f41a22`

**Intent and problem:** Make the minimal profile verifier enforce its required storage layout rather than only aggregate RAM limits.

**What changed:** Separate frame payload bytes from transfer ownership metadata; verify actual linked 384-byte event, 64-byte epoch and 256-byte frame symbols; reject named dictionary/worker/health/panic/object storage families.

**Design rationale and trade-offs:** An aggregate budget could pass after adding an optional component while shrinking a required buffer. Actual symbol sizes establish both required capacities. The convention requires future storage families to be classified; it is not proof against arbitrary unclassified data. Buffer ownership transitions remain unchanged.

**Validation:** The composition regression failed with the checker absent, then passed capacity and optional-family negative cases. Native31/31 and focused13 profile tests passed; actual M0+/M4 images remained within synthetic flash/static limits. Scoped re-review approved the fix.

**References:** [Linked verifier](tools/verify_profiles.py); [Composition tests](tests/cli/test_profiles.py); [Limits](docs/guides/profiles.md).

## 119. fix(build): isolate profile verification builds

Commit: `26e036687f24`

**Intent and problem:** Prevent stale CMake caches or ambient compiler flags from changing the measured configuration while the report describes pinned settings.

**What changed:** Build each verification in a fresh retained directory, explicitly select soft ABI/empty FPU/-Os and remove compiler/CMake flag and search-path overrides from the child environment.

**Design rationale and trade-offs:** Reusing a poisoned cache produced an -O0 image while the report still described -Os. Fresh controlled inputs make the resource result reproducible and auditable. Directories accumulate deliberately instead of deleting user-visible prior results.

**Validation:** A poisoned-cache/environment regression failed before isolation and passed afterward; focused13 profile tests passed. The fresh combined root run after integration passed270 Python tests with one Windows symlink-privilege skip and31 native suites. Initial rerun without the tool PATH failed dependency checks; the prescribed environment was restored before the successful run.

**References:** [Verifier isolation](tools/verify_profiles.py); [Cache/environment regression](tests/cli/test_profiles.py); [Profile guide](docs/guides/profiles.md).

## 120. docs(sdk): explain reviewed kernel events and profile checks

Commit: `1505fdbf1dc9`

**Intent and problem:** Make the implemented event and resource-verification work reviewable one commit at a time and replace stale progress claims with verified current status.

**What changed:** Document18 integrated kernel-event commits and2 profile review fixes individually, with intent, changes, engineering rationale, validation and primary local references. Update the public task matrix and distinguish implemented poll/event behavior from unfinished profiles, worker, health, transports, flight and hardware generation.

**Design rationale and trade-offs:** The task worktree histories stay available, but the requested root ledger should let a reader navigate the canonical branch directly. Dated evidence receipts remain historical; current status links them without rewriting their recorded source revision. Actual compiled resources and compiler stack estimates remain separate from hardware proof.

**Validation:** Fresh integrated Python270passed/1 Windows symlink-privilege skip; native31/31 default and35/35 all-category; legacy11/11 and bridge79pass. Actual controlled M0+/M4 minimal links5278/4822flash and968static bytes, with linked composition and budget checks. Repository394original/262immutable/77links checks and scoped whitespace check pass. Source-audit adapter extension is independently reviewed but committed separately.

**References:** [Current progress](docs/reports/portable-sdk-progress.md); [Kernel integration](docs/guides/freertos-integration.md); [Profile verification](docs/guides/profiles.md); [Approved implementation plan](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md).

## 121. fix(audit): include active FreeRTOS adapter sources

Commit: `7f1bf1427f66`

**Intent and problem:** Keep the default allocation-source scan complete for the active modern SDK after adding the kernel adapter.

**What changed:** Add the explicit FreeRTOS source directory to default coverage; extend the fixture with a hook allocation call and verify its detection. Retain direct-file-only discovery and exclusion of nested third-party, archive, compatibility and test sources. Correct the public source-count status.

**Design rationale and trade-offs:** A clean scan is misleading if new production modules are outside its scope. The explicit root list now includes18 current files while preserving ownership boundaries. Source scanning remains supplemental evidence; it does not establish linked or runtime allocation behavior.

**Validation:** The focused fixture first failed because trace_hooks.c was omitted. After the change all26 resource regressions passed with the real Arm fixture. The actual source-only CLI selected18files with zero findings; graphify update succeeded. Independent scoped review approved both specification compliance and quality with no findings. Repository preservation/link checks pass.

**References:** [Source scanner](tools/audit_allocations.py); [Coverage regression](tests/cli/test_resource_tools.py); [Current scope and limits](docs/reports/portable-sdk-progress.md).

## 122. fix(sdk): break observation continuity after recording pause

Commit: `70146b940eef`

**Intent and problem:** Prevent the host from reconstructing a plausible schedule interval through an intentional period when recording was stopped.

**What changed:** Advance the declared clock epoch at unchanged frequency when an initialized previously-started recorder resumes. Add an explicit recording-pause reason, preserve first/idempotent start behavior, fail closed on exhausted epochs and cover old queued records plus in-flight/READY bytes and reentrant service.

**Design rationale and trade-offs:** Stopped calls correctly consume neither sequence numbers nor drops, so sequence continuity cannot signal the missing observation period. A new epoch uses the established conservative host invalidation path without changing the frozen frame/record layouts or discarding queued evidence. An undeclared clock remains undeclared.

**Validation:** Actual C-to-host regression initially included a false blocked55–70 interval, then passed after the epoch change. Native32/32 and focused10schedule tests passed. Review found a separate stale ISR nesting issue, corrected in the following commit before integration. Parent combined Python271passed/1Windows symlink skip and actual M0+/M4 links passed after both fixes.

**References:** [Pause contract](docs/guides/polling.md); [C-to-host regression](tests/integration/test_schedule_reconstruction.py); [Clock epochs](sdk/include/rtostwin/clock.h).

## 123. fix(sdk): reset ISR nesting across recording pauses

Commit: `e2853b537f9d`

**Intent and problem:** Allow healthy interrupt observations to recover when an enter/exit pair straddles stop and resume.

**What changed:** Clear only ISR nesting and overflow bookkeeping under the saved-mask lifecycle lock on the running-to-stopped transition. Preserve ring records, sequence, epoch tags, drop totals and transport ownership. Stopped calls stay NOT_READY; an unmatched post-resume exit is INVALID; new observed pairs restart at depth one.

**Design rationale and trade-offs:** A filtered exit formerly left stale depth that the host, correctly reset by the new epoch, could not match. Resetting observation-only nesting at the boundary allows recovery without inventing a continuous interrupt interval. Overflow saturation remains fail-closed during ordinary uninterrupted recording; an explicit pause begins a new observation period.

**Validation:** The new C-to-host case first lacked the healthy IRQ72–75 interval, and native stale-exit regression first returned OK instead of INVALID. After correction10schedule tests,32default and36ISR-enabled native suites passed in the child; scoped re-review approved the original High finding with no new issues. Root integrated both commits and passed271Python/1skip; unchanged static968B, minimal flash5334/4878B on actual M0+/M4 fixtures. Hardware timing/stack remain unmeasured.

**References:** [Pause and unmatched exit semantics](docs/guides/polling.md); [Nesting regressions](tests/unit/test_freertos_events.c); [Host recovery](tests/integration/test_schedule_reconstruction.py).

## 124. docs(sdk): record verified recording pause behavior

Commit: `8168e9371c62`

**Intent and problem:** Record both reviewed lifecycle corrections and their actual integrated verification before extending profile source selection.

**What changed:** Add individual explanations for observation-epoch and ISR nesting fixes; update current progress, measured compiled fixture sizes and explicit pending sanitizer/hardware gates.

**Design rationale and trade-offs:** An intentional recording pause is missing evidence even when event sequences remain contiguous. The public status must explain that boundary and preserve historical verification dates rather than attributing earlier sanitizer results to later source changes.

**Validation:** Both pause commits passed scoped re-review. Root Python271passed/1skip, native32/32 and actual M0+/M4 profile links passed. ISR-enabled child36/36 passed; parent later37/37 includes the independently reviewed reference-service addition. Repository preservation/link checks pass. No hardware timing, runtime stack or capture claim.

**References:** [Progress](docs/reports/portable-sdk-progress.md); [Polling/lifecycle guide](docs/guides/polling.md); [Pause regression](tests/integration/test_schedule_reconstruction.py).

## 125. feat(examples): service events from the existing application task

Commit: `4045c9f66816`

**Intent and problem:** Make the reference firmware exercise the implemented public recording and polling path while preserving normal application progress under backpressure.

**What changed:** Add a common fixed-work helper: event0x8000 carries iteration and nominal service spacing, poll(4) runs every second iteration. Call it from the existing task, expose debugger statuses, add explicit firmware source entries and document physical/nominal limits. Add a native actual-SDK test for unavailable/busy/recovered transport.

**Design rationale and trade-offs:** An SDK can link successfully while its reference application never records or drains events. This connection demonstrates the real integration calls without another task. Expected refusal/full states are diagnostics rather than fatal application assertions. The MSPM0 missing backend stays UNSUPPORTED; the F401 IRQ completion path remains unchanged. Relative tick delay is not a certified event rate or deadline.

**Validation:** REDconfigure failed for absent helper source. GREENactual-SDK native regression proves first-iteration no service, zero accepted bytes on unsupported/busy, bounded4records, drops under sustained refusal and resumed event progress after inline acceptance. Default33/33 and all-category37/37 suites pass. Actual pinned GCC13.3.1/Freertos11.1.0 F401 and MSPM0 ELF/BIN/map build, whole-image text/data/bss9476/16/5064 and9020/12/5040bytes. Independent scoped review approves spec and quality with no findings; repository preservation/link check and graph refresh pass. No hardware capture/stack/timing claim.

**References:** [Common application service](examples/common/application_service.c); [Backpressure regression](tests/unit/test_example_service.c); [F401 build](examples/stm32f401re/README.md); [MSPM0 limits](examples/ti_mspm0g3507/README.md).

## 126. test(examples): record public service firmware provenance

Commit: `a3067e1a146e`

**Intent and problem:** Preserve the actual compile/link identities for the newly connected reference applications without replacing the earlier lifecycle-only evidence.

**What changed:** Add a dated receipt with the canonical source revision, compiler and owned-input hashes, both ELF/BIN/map hashes, GNU build IDs, whole-image section sizes and explicit hardware/stream-identity limits. Refresh the status of rerun Arm and sanitizer checks.

**Design rationale and trade-offs:** A compiled image and a hardware capture answer different questions. Immutable dated receipts let later changes be compared against their exact inputs while keeping unsupported transports and unmeasured runtime costs visible. GNU ELF build IDs are not silently inserted into the stream; the application still must provide identities explicitly.

**Validation:** Final incremental builds succeeded with unchanged owned-source hashes. F401 buildIDc1f5f9253a8e87b0e6a30778210439f0207695bc and MSPM0a31532abb3c0391d5edb063399d0ae0ff1a903f9 match readelf. Seven actual Cortex-M archive/install/consumer links and eight WSL ASan/UBSan suites reran successfully after pause/reference changes. Whole-image sizes remain9476/16/5064 and9020/12/5040text/data/bss; hardware false and incremental SDK measurement false are explicit. Existing262 immutable history files remain unchanged.

**References:** [New reference receipt](evidence/portable-sdk/builds/2026-11-09-a4-reference-service.json); [Earlier lifecycle receipt](evidence/portable-sdk/builds/2026-11-09-a2-initial.json); [Build commands and limits](examples/stm32f401re/README.md).

## 127. feat(sdk): bound object registry by configuration

Commit: `514cef4ed9ec`

**Intent and problem:** Make dictionary storage a configured bounded resource while retaining stable object lifetimes.

**What changed:** Expose an object limit from1to32, derive registry sentinel/token checks/map sizes from it and include nondefault limits in generated guards and the compatibility fingerprint.

**Design rationale and trade-offs:** Trace users need to choose a storage limit rather than always allocate32objects. Keeping the reviewed upper bound and existing token representation preserves generation retirement and constant indexed lookup. The default32 contribution is zero so the prior minimal fingerprint stays unchanged.

**Validation:** Capacity2 compilation first failed on the fixed macro; after implementation allocation/FULL,26-byte snapshots, reuse and stale-token checks pass. Default native33/33, trace limits1and2 native34/34 and actual linked trace-two registry32bytes/maps26bytes pass in the reviewed task.

**References:** [Registry](sdk/adapters/freertos/src/objects.c); [Configured capacity tests](tests/unit/test_freertos_objects.c); [Profile limits](docs/guides/profiles.md).

## 128. refactor(sdk): isolate caller-owned clock utility

Commit: `cd1dd9a07550`

**Intent and problem:** Keep the guarded32-bit clock extension reusable without pulling in global SDK clock state or a port in disabled builds.

**What changed:** Extract the existing caller-owned reset/sample implementation into a shared explicit source file; enabled and disabled source lists select the same utility.

**Design rationale and trade-offs:** Duplicating the utility would allow wrap/guard semantics to diverge by profile. Separating pure caller-owned state from global lifecycle state preserves API linkage and lets disabled consumers use it without linking recorder or transport state.

**Validation:** Existing wrap, missed-service, reset and clock tests pass. Actual no-port disabled consumers link; shared utility has no hidden global storage. Default native and actual M0+/M4 resource checks pass.

**References:** [Shared clock utility](sdk/src/core/clock32.c); [Clock tests](tests/unit/test_clock.c); [Public clock contract](sdk/include/rtostwin/clock.h).

## 129. feat(sdk): select disabled minimal and trace profiles

Commit: `1f86f1f89024`

**Intent and problem:** Make selected resource profiles control real source and storage rather than only package labels.

**What changed:** Add canonical source selection and generated profile guards; enforce exact minimal16slots/two128-byte buffers/application masks; allow configured trace mask15; implement stateless disabled APIs and automatic macro argument elision. Reject health/flight until implemented.

**Design rationale and trade-offs:** Source selection removes dependencies before linking. Disabled valid init validates configuration and start/stop are constant successful no-ops so ordinary startup assertions do not halt the application; record/poll/features remain explicitly unsupported. Its lifecycle has no initialized-state tracking by design. Profile contributes to fingerprint while default minimal remains compatible.

**Validation:** Disabled initially failed no-port linking; invalid minimal and unavailable feature configurations initially compiled unexpectedly. Tests pass after source/validation changes. Revised disabled startup regression first failed on UNSUPPORTED then passed. Public widths/frozen bytes unchanged; actual minimal remains5334/4878flash and968static on M0+/M4. Full health/flight/worker and hardware certification remain open.

**References:** [Profile source selection](sdk/CMakeLists.txt); [Disabled API policy](docs/guides/profiles.md); [Selection regressions](tests/integration/test_profile_selection.py).

## 130. feat(cli): validate and package available profiles

Commit: `9bdb8cc1eb50`

**Intent and problem:** Keep CLI validation, build arguments and installed-package inspection consistent with actual available SDK profiles.

**What changed:** Support disabled/minimal/trace configuration and profile defaults, pass object/profile settings to CMake, validate strict optional object capacity and inspect actual Arm packages. Retain prior schema1 minimal normalization and installed-header compatibility.

**Design rationale and trade-offs:** A successful package must identify its compiled policy and capacities. Normalized defaults keep existing minimal identities stable while nondefault limits and other profiles carry explicit identity. Health/flight requests fail visibly until the corresponding features exist.

**Validation:** CLI initially rejected the object field and accepted an invalid minimal capacity; corrected tests pass. Actual disabled/trace Arm build+inspect initially rejected profile identities, then passed. The review identified an overly broad legacy exception, corrected separately before integration.

**References:** [CLI configuration](host/cli/src/rtostwin_cli/config.py); [Build arguments](host/cli/src/rtostwin_cli/build.py); [Package inspector](host/cli/src/rtostwin_cli/manifest.py).

## 131. test(sdk): exercise disabled root build

Commit: `ba166c459371`

**Intent and problem:** Make the documented repository-root disabled build usable with testing enabled.

**What changed:** Select meaningful disabled API/elision tests instead of enabled recorder/protocol fixtures while retaining the11applicable legacy suites.

**Design rationale and trade-offs:** An external no-port consumer alone did not test the normal root build: enabled fixtures referenced deliberately absent internals. Profile-aware test selection preserves useful checks and avoids making a valid disabled build fail or silently selecting no tests.

**Validation:** Root disabled configure/build first failed on protocol/ring references. Corrected build and CTest --no-tests=error pass12/12, including legacy tests and no-port disabled behavior.

**References:** [Unit source selection](tests/unit/CMakeLists.txt); [Profile selection tests](tests/integration/test_profile_selection.py).

## 132. test(sdk): audit disabled and bounded trace links

Commit: `a09e6bc88993`

**Intent and problem:** Verify selected profiles in actual linked Arm images and keep production source coverage explicit.

**What changed:** Extend the controlled M0+/M4 verifier with whole-library disabled and trace-two consumers; check no disabled mutable storage/port references and actual registry/map sizes. Give registry storage a unique audit symbol and cover new source files.

**Design rationale and trade-offs:** Macro-only elision does not establish that direct disabled APIs are independent of the enabled library. Aggregate RAM totals also cannot prove a configured dictionary limit. Named linked symbols and full images provide complementary compiled evidence; runtime stack and allocation interposition remain separate.

**Validation:** Absent linked cases first failed; trace audit then exposed ambiguous generic slot symbols. Corrected actual links show zero macro-only SDK bytes, no whole-disabled mutable storage/port dependency,32-byte two-object registry and26-byte map buffers. Minimal composition, fresh-build provenance and explicit budgets still pass.

**References:** [Actual linked verifier](tools/verify_profiles.py); [Profile fixtures](tests/integration/profiles/consumer.c); [Linked regressions](tests/cli/test_profiles.py).

## 133. test(sdk): cover single-entry registry boundary

Commit: `9daba457ff41`

**Intent and problem:** Keep the smallest supported object capacity usable through adapter tests.

**What changed:** Make the adapter fixture assert FULL at its one-entry boundary rather than demand a second object; retain larger scenario fixtures only where enough slots exist.

**Design rationale and trade-offs:** A configured bound is meaningful only if the supported lower boundary is tested. Tests should require exhaustion at capacity rather than accidentally encode the default allocation size as a product requirement.

**Validation:** Trace capacity-one CTest first failed on the fixture's second allocation expectation; corrected full capacity-one suite passed34/34. Capacity-two and default limits also pass.

**References:** [Adapter test](tests/unit/test_freertos_adapter.c); [Capacity contract](docs/guides/profiles.md).

## 134. test(sdk): reject profile-only archive mismatch

Commit: `a440d2835b33`

**Intent and problem:** Prove that otherwise identical application and archive configurations cannot silently disagree on selected profile.

**What changed:** Add a negative consumer case differing only in profile identity and require configuration mismatch.

**Design rationale and trade-offs:** Buffer/category mismatch checks would not catch a missing profile contribution if another field happened to differ too. A profile-only case isolates that compatibility requirement.

**Validation:** The additive profile-only regression passes after the main child299passed/1skip run. Installed-header conflicting defines and object-capacity mismatches remain covered separately.

**References:** [Installed package regressions](tests/cli/test_package.py); [Generated guards](sdk/cmake/build_config.h.in).

## 135. fix(cli): restrict legacy profile inspection

Commit: `776a958b7aad`

**Intent and problem:** Limit old-header compatibility to prior minimal packages rather than accept incomplete current trace/disabled identities.

**What changed:** Require normalized object capacity and its generated guard for trace/disabled; recognize the coherent prior minimal guard form and reject partial/malformed current guards. Keep normalization/build output aligned with inspection.

**Design rationale and trade-offs:** A default value is not a substitute for a required compatibility guard. Broad defaulting let a rehashed package lose consumer mismatch protection while still passing inspection. The old minimal shape is preserved deliberately, while current profiles carry complete metadata.

**Validation:** Seven new cases first accepted missing/partial metadata and failed; corrected focused inspection/config/build tests passed83with1Windows privilege skip, including actual default32 trace/disabled Arm packages. Full integrated Python312passed/1skip, native34minimal/38trace/12disabled passed. Scoped re-review approved the original finding and found no new actionable issues; old-minimal fixtures remain accepted.

**References:** [Manifest validation](host/cli/src/rtostwin_cli/manifest.py); [Inspection regressions](tests/cli/test_manifest.py); [CLI profile configuration](host/cli/src/rtostwin_cli/config.py).

## 136. docs(sdk): explain reviewed profile source selection

Commit: `5fe676e4ccc8`

**Intent and problem:** Record the real disabled/minimal/trace implementation and its reviewed compatibility correction without claiming unavailable bundles or hardware certification.

**What changed:** Explain all9integrated focused profile commits individually in the requested ledger; refresh public source/CLI/storage behavior, exact software checks and remaining gates. Keep prior evidence receipts tied to their recorded revisions.

**Design rationale and trade-offs:** A named profile must control sources, storage and package identity together. Disabled startup uses validated no-op init/start/stop so a profile change does not halt normal application startup; recording and unavailable features still refuse explicitly. Old minimal header compatibility is narrow and tested. Health/flight require their actual later implementations, and measured caller stack remains an open release gate.

**Validation:** Independent review round1 corrected the legacy exception; scoped re-review passes spec and quality. Integrated312Python/1Windows symlink skip,34minimal/38trace/12disabled native suites, actual M0+/M4 disabled/minimal/trace links and20source files/0allocation findings pass. Minimal5334/4878flash and968static bytes remain synthetic results.394original/262immutable/76link checks and graph refresh pass. Only CMake append conflict was resolved by retaining both example-service and capacity suites; both execute successfully. Protocol-stack remediation is separate ongoing work, not counted complete.

**References:** [Current progress](docs/reports/portable-sdk-progress.md); [Profile policy](docs/guides/profiles.md); [Actual linked verifier](tools/verify_profiles.py); [Package inspection](host/cli/src/rtostwin_cli/manifest.py).

## 137. fix(protocol): reduce preparation compiler frame

Commit: `c3ba16d1a401`

**Intent and problem:** Remove unnecessary overlapping protocol temporaries after a real M0+ compiler path exceeded the caller-stack release target.

**What changed:** Share SESSION/LOSS/EVENT payload workspace in a local union, pass caller workspace to the private session helper and re-peek the original event head after loss sampling. Abort without consuming if that defensive read fails or changes epoch. Add an actual linked compiler-frame regression with a160-byte local preparation limit.

**Design rationale and trade-offs:** Mutually exclusive selected frame types do not need simultaneous payload storage. A local workspace saves caller stack without spending scarce static RAM or making pure encoders nonreentrant. A bounded extra peek preserves original epoch/timestamp evidence and accepted-frame ownership. This pulls a measured compiler issue forward from R1; it does not certify runtime stack.

**Validation:** Actual pinned M0+ test first failed at200bytes and passed at152; M4prepare144. Static remains968bytes; flash5358/4906,24/28bytes higher. Partial nested encoder path296to248bytes excludes otherport/library/IRQ costs. Parent313Python/1skip,34minimal/38trace native,7Armconsumerlinks,8WSLsanitizers and actual M0+/M4 profile budgets pass. Independent spec/quality review passes; two minor coverage observations are retained for final review: defensive re-peek/LOSS injection and explicit test-environment compiler pinning.

**References:** [Serialized preparation](sdk/src/protocol/metadata.c); [Actual compiler regression](tests/integration/test_protocol_stack.py); [Resource separation](docs/guides/profiles.md); [Measured release target](docs/superpowers/specs/2026-11-08-portable-sdk-prd-design.md).

## 138. docs(sdk): record protocol stack preparation evidence

Commit: `6d76169bb274`

**Intent and problem:** Keep current resource results and the remaining runtime-stack gate clear after the localized compiler-stack improvement.

**What changed:** Record the focused fix and its trade-offs in the requested ledger; update compiled flash/frame sizes and fresh integrated verification status while retaining hardware limits.

**Design rationale and trade-offs:** A smaller per-function compiler frame and a partial call-path sum are useful optimization evidence, but neither proves whole runtime stack use. The status now states both the improvement and what still must be measured. Worker/health and the remaining SDK additions continue independently.

**Validation:** Fresh root313Python/1skip,34minimal/38trace native,7actualArmarchive/install/consumer links,8actualWSLsanitizer suites and controlled M0+/M4 resource images pass. Disabled12/12 was verified before the non-disabled-only stack change. Repository394original/262immutable/76active links and graph refresh pass. No hardware claim or release target relaxation.

**References:** [Current progress](docs/reports/portable-sdk-progress.md); [Linked verifier](tools/verify_profiles.py); [Protocol resource regression](tests/integration/test_protocol_stack.py).

## 139. feat(cli): retain bounded raw capture bundles

Commit: `41e9923b260b`

**Intent and problem:** Save raw telemetry and observable capture errors without the legacy metrics bridge or overwriting an existing capture.

**What changed:** Add CaptureSource/CaptureLimits/capture_stream and regular-file input. A fresh directory retains raw.bin, streamed errors.jsonl and capture.json with exact hash/counts, termination and validation state. Bound chunks/bytes/duration/decoder buffers, flat metadata and diagnostic messages; preserve partial data on source or output failure. Raw mode retains legacy/opaque bytes; v2 mode counts framing diagnostics without rewriting the stream.

**Design rationale and trade-offs:** Capturing bytes and validating frames are separate outcomes: corruption stays in the raw evidence, while source failures and interruption remain explicit. Exclusive output creation precedes source open. Bounded flat metadata and safe diagnostic formatting avoid large source-controlled allocations. This is the capture library/file stage; serial/stdin/CLI adapters follow and physical UART/backend gates stay open.

**Validation:** Missing-module RED, then interrupt-validation RED and35focused tests GREEN after2review rounds. Tests cover fragmentation/golden CRC/truncation, exact hash/prefix, limits/idle waits, existing-output protection, open/read/close failures, interrupts including close failure, bounded exception/metadata handling, EOF-contract failures and disk failure. Scoped re-review approves all5findings. Approved childfiles a3b3408/d9b3e70 copied only after unchanged parent preimage hashes matched. Parent35core+10adapter-in-progress tests pass. No hardware capture claim.

**References:** [Capture core](host/cli/src/rtostwin_cli/capture.py); [Capture regressions](tests/integration/test_uart_capture.py); [Approved A6 interface](docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md); [Bounded v2 framing](host/cli/src/rtostwin_cli/wire.py).

## 140. feat(sdk): add opt-in static FreeRTOS service worker

Commit: `51846ee2f91f`

**Intent and problem:** Offer periodic service from an explicitly created task while keeping application-driven polling as the default.

**What changed:** Add a default-off compiled worker option, versioned RTOS-specific config and caller TCB/stack API. Copy scalar configuration under a short singleton reservation, create the task after unlocking, retry cleanly after creation failure and call bounded poll once before each relative delay. Restrict selection to trace and the optional adapter; disabled static allocation returns UNSUPPORTED.

**Design rationale and trade-offs:** The caller owns task storage, lifetime, priority, period and budget. A system-lifetime singleton prevents repeated calls reusing live buffers. Relative delay avoids a catch-up loop after a delayed wake. No SDK init/record call creates the task, and no receiver wait is introduced. Rate changes do not change priority. SDK stop/reinit leaves the explicit worker task alive.

**Validation:** Initial test failed to compile for absent worker.c, then passed; later boundary cases were added after initial implementation rather than each observed failing first. Native fake covers storage forwarding, temporary scalar config, overlap/alignment, prefix, failed create/retry, repeated/reentrant start and poll-then-delay on BUSY. Actual pinned FreeRTOS static-on/off compiles and synthetic links pass. Default/trace suites passed 36/40. Configured stack floor was strengthened in the later focused fix.

**References:** [Worker API](sdk/adapters/freertos/include/rtostwin_freertos_worker.h); [Worker implementation](sdk/adapters/freertos/src/worker.c); [Explicit lifetime and costs](docs/guides/freertos-integration.md).

## 141. feat(cli): identify static worker in SDK packages

Commit: `7bebedd10c9f`

**Intent and problem:** Make compiled worker availability visible and reject configurations that could silently add it to minimal or disabled builds.

**What changed:** Validate and normalize sdk.static_worker, pass it through builds, include the feature in the fingerprint and require its enabled header/archive contract. Keep feature-off normalized identities compatible and separate caller storage from unmeasured runtime costs.

**Design rationale and trade-offs:** Selecting code and starting a task are separate explicit actions. Package identity must describe compiled availability even when the application has not called start. Default-off keeps existing resource profiles unchanged. Later review fixes make archive and complete header verification stronger.

**Validation:** Missing config field, accepted explicit-zero normalized field, deleted guard and absent worker resource classifications were observed RED, then corrected. Actual enabled Arm package build/inspect and feature-off package tests pass. No automatic task creation or measured resource claim.

**References:** [CLI feature validation](host/cli/src/rtostwin_cli/config.py); [Package inspection](host/cli/src/rtostwin_cli/manifest.py); [Worker package tests](tests/cli/test_static_worker_config.py).

## 142. test(sdk): cover worker tick and depth truncation

Commit: `695bd5e7491e`

**Intent and problem:** Reject a public 32-bit period or depth that cannot be represented by the configured kernel type.

**What changed:** Use narrow fake kernel types and assert that values beyond their range fail before task creation.

**Design rationale and trade-offs:** A positive value can wrap to zero or a much smaller stack when converted. Checking the round trip to TickType_t and configSTACK_DEPTH_TYPE preserves the caller's request rather than silently changing timing or storage.

**Validation:** Both static-worker native suites pass with the added conversion cases. The report distinguishes these post-implementation additions from the initial missing-file RED.

**References:** [Worker tests](tests/unit/test_static_worker.c); [Validation](sdk/adapters/freertos/src/worker.c).

## 143. fix(cli): verify worker function in package archive

Commit: `89b6eaef4b7d`

**Intent and problem:** Require an actual worker implementation when a package advertises the feature.

**What changed:** Inspect Arm archive ELF symbol tables for a defined global worker function in an executable section; reject missing, undefined or non-function lookalikes.

**Design rationale and trade-offs:** A filename or raw byte substring does not establish a callable implementation. Bounded ELF symbol inspection ties availability to actual code while keeping inspection offline.

**Validation:** The missing verifier first failed its new test. Focused CLI/manifest tests passed 38/38 after implementation, including an actual enabled package. Subsequent review strengthened required headers and active compatibility guards separately.

**References:** [Archive inspection](host/cli/src/rtostwin_cli/manifest.py); [Feature package regressions](tests/cli/test_static_worker_config.py).

## 144. fix(cli): enforce complete worker header contract

Commit: `ed8368254d75`

**Intent and problem:** Prevent an enabled package from passing inspection after losing its public API or effective header/archive mismatch checks.

**What changed:** Require worker and adapter public headers and a versioned canonical schema-1/SDK 0.2.0 header contract. Verify normalized source-header digests and the fully substituted generated header, including active guard/error placement and actual fingerprint expression. Preserve feature-off legacy behavior.

**Design rationale and trade-offs:** The original checks accepted a removed error directive or a fingerprint term left only in a comment. Matching the complete known contract avoids pretending to parse arbitrary C semantics. Future worker-enabled header changes require a deliberate versioned rule update; that maintenance cost is explicit.

**Validation:** Four rehashed-package regressions failed before correction. Focused package/manifest/build tests passed 75 with one Windows symlink skip, including real Arm installed consumers rejecting feature-only define/fingerprint mismatches. Independent scoped re-review approved both P1 findings; canonical hashes/template match the current source.

**References:** [Canonical package contract](host/cli/src/rtostwin_cli/manifest.py); [Rehashed package tests](tests/cli/test_static_worker_config.py); [Integration guide](docs/guides/freertos-integration.md).

## 145. fix(sdk): reject undersized static worker stacks

Commit: `7df386cd83d0`

**Intent and problem:** Stop an obviously undersized buffer reaching FreeRTOS initial-context writes during task creation.

**What changed:** Reject depths below configMINIMAL_STACK_SIZE before singleton reservation or kernel calls; add one-word, minimum-minus-one and exact-minimum tests and document the configured floor.

**Design rationale and trade-offs:** Pinned CM0/CM4F initialization writes multiple context words below the supplied top. A nonzero check alone accepted one word and could corrupt caller memory before the task ran. The configured idle-task minimum is a conservative SDK floor; callers still need a valid port configuration, adequate runtime stack and target high-water measurements.

**Validation:** Depth 1 and minimum-minus-one separately failed RED by reaching task creation and returning NOT_READY. After correction both native worker suites and all three pinned-kernel compile/link cases pass; exact minimum reaches creation. Independent scoped re-review approved the P1 fix. Public header and canonical package contract remain unchanged.

**References:** [Stack validation](sdk/adapters/freertos/src/worker.c); [Boundary regressions](tests/unit/test_static_worker.c); [Runtime sizing limitations](docs/guides/freertos-integration.md).

## 146. docs(sdk): explain static worker implementation and fixes

Commit: `2fc46b838283`

**Intent and problem:** Keep the optional worker and both reviewed correction rounds navigable in the requested commit ledger.

**What changed:** Add individual explanations for all six worker/API/package/validation commits, including explicit lifetime, compiled availability, actual archive code, canonical header rules and the configured stack floor.

**Design rationale and trade-offs:** The worker must be an explicit resource choice and must not make application work wait for telemetry. Its caller-owned TCB/stack, system lifetime and configured priority/period remain visible. Package integrity and rejecting a one-word stack are separate correctness concerns, with separate fixes and regression evidence. Health sampling and physical scheduling remain pending.

**Validation:** Independent review round 1 addressed two package P1 findings; integration review round 2 addressed the stack-floor P1. Scoped re-reviews pass. Native default/trace suites passed 36/40; final floor checks passed both worker suites and three actual pinned-kernel compile/link cases. Focused package tests passed 75 with one Windows symlink skip. Selected synthetic fixture reports 512-byte caller stack, 92-byte caller TCB and 12-byte control storage; runtime stack and physical timing are unmeasured. Capture integration receives its own focused commits and final combined run.

**References:** [Worker integration and lifetime](docs/guides/freertos-integration.md); [Worker source](sdk/adapters/freertos/src/worker.c); [Kernel integration tests](tests/integration/test_static_worker_kernel.py); [Package tests](tests/cli/test_static_worker_config.py).

## 147. feat(capture): add bounded stdin and serial sources

Commit: `f39a7527a5f5`

**Intent and problem:** Read binary stdin and serial streams without leaving an idle reader behind or pulling in the metrics bridge.

**What changed:** Add stdin descriptor duplication, Windows binary pipe polling and POSIX select, with finite idle waits and explicit EOF. Add delayed serial opening through optional pyserial 3.5, explicit 8N1/no flow control, inactive DTR/RTS and bounded timeouts. Validate source settings and allow only real devices or local loopback URLs.

**Design rationale and trade-offs:** A blocking stdin read can defeat a capture duration, while a detached reader thread can consume data after capture ends. Direct bounded pipe readiness avoids both. Serial setup occurs after exclusive output creation; imported optional modules do not open a port. Caller stdin remains open, and serial resources are owned by the source. Driver control-line behavior remains documented rather than assumed harmless.

**Validation:** The source test initially failed on the missing module. Ten source tests pass, including actual Windows binary file/pipe data with Ctrl-Z and CRLF bytes, idle pipe timeout followed by a new consumer, EOF, no device open for existing output, serial settings and actual pyserial 3.5 loopback. Core plus CLI source suite passes 59 tests after integration. Independent scoped re-review passes; no physical serial device was opened.

**References:** [Sources](host/cli/src/rtostwin_cli/capture_sources.py); [Source tests](tests/integration/test_capture_sources.py); [pySerial API](https://pyserial.readthedocs.io/en/latest/pyserial_api.html); [Microsoft pipe readiness API](https://learn.microsoft.com/windows/win32/api/namedpipeapi/nf-namedpipeapi-peeknamedpipe).

## 148. feat(cli): expose bounded telemetry capture

Commit: `0315bcfff146`

**Intent and problem:** Make file, stdin and serial capture available as a real CLI command with preserved partial evidence and clear termination results.

**What changed:** Add mutually exclusive source options, new output directory, byte/time/chunk/frame bounds and raw/v2 validation. Declare optional pyserial 3.5 packaging, report source/output failures and interrupts, reject ignored baud settings and document platform-specific binary stdin and output semantics. Keep normal package commands usable without serial dependencies.

**Design rationale and trade-offs:** The command validates limits before source selection and never rewrites an existing capture. Usage errors retain the project's argparse code 2; semantic/source/output failures use 1, help/completion 0, interruption 130. The earlier generic request-error wording was clarified rather than changing every parser. A filesystem failure can preserve a prefix without being able to save capture.json; the guide now states that limit.

**Validation:** All six initial CLI cases failed because capture was absent. After implementation and review correction, 59 core/source/CLI cases pass, including subprocess binary and idle stdin, malformed/missing/conflicting arguments, help and failure exits. Standalone offline wheel capture passed from an unrelated directory, with no serial/scipy/numpy import for file input. Optional dependency is declared, and actual loopback passed. Scoped specification and quality re-review approve both findings. Hardware and full A6 backend gates remain open.

**References:** [CLI command](host/cli/src/rtostwin_cli/cli.py); [Command regressions](tests/cli/test_capture_command.py); [Capture guide](docs/guides/capture.md); [Optional dependency](pyproject.toml).

## 149. test(capture): replay actual producer output

Commit: `5456db0000a9`

**Intent and problem:** Verify that captured C-produced bytes retain their host meaning across file capture and fragmented replay.

**What changed:** Feed the existing actual C service-model streams through FileSource/capture_stream, require exact raw equality and framing counts, then decode the saved prefix into the real session state with restored metadata and clock context.

**Design rationale and trade-offs:** Golden byte tests and adapter mocks do not alone cross the C encoder, capture persistence and host recovery boundaries. Reusing the existing frame-54/frame-128 producer fixtures avoids duplicating their model and keeps hardware assumptions explicit.

**Validation:** Both actual producer cases pass with reads of 37 and 43 bytes, zero framing diagnostics, exact raw bytes and recovered host baseline/clock. This is software/file evidence, not a physical UART capture or a 60-second hardware performance result.

**References:** [Producer capture round trip](tests/integration/test_v2_recovery.py); [Producer model](tests/integration/stream_producer.c); [Capture output contract](docs/guides/capture.md).

## 150. feat(uplink): submit frames through application connections

Commit: `f2ecc2e4b814`

**Intent and problem:** Let an existing application connection carry complete SDK frames without adding a network stack or waiting in recording hooks.

**What changed:** Added ABI1 copied/deferred uplink configuration, explicit application-port binding example, serialized ownership and monotonic completion tokens. Refusals retain exact retry bytes; inline deferred completion is latched until acceptance; stale/duplicate callbacks are rejected. Added real core/port and exhaustion tests and integration guide; refreshed current progress.

**Design rationale and trade-offs:** Reuse the application port rather than introduce conflicting port symbols. Copy mode releases only after independent application storage is accepted; deferred mode releases only after confirmed reader quiescence. Keeping COMPLETING active through core release prevents a new owner from being released by the previous callback. Tokens fail closed before wrap and cannot reset on configure/init. The application must obey its copy/cancel contract; gateway delivery is separate evidence.

**Validation:** TDD configure initially failed on absent adapter. Two focused native suites pass, full minimal CTest38/38 passes, pinned Arm13.3.1 M0+ strict compilation passes. Independent scoped spec and code-quality review both PASS. graphify update completed; git diff --check clean. A mistakenly rerun P0-only --migration-freeze check correctly rejects already-approved A1 behavior changes; current repository checks run without that historical flag.

**References:** Approved implementation plan A6-2 and PRD transport ownership contract; sdk/include/rtostwin/port.h and sdk/src/core/transfer.c; docs/guides/application-uplink.md. No external code copied.

## 151. feat(rtt): add dedicated nonblocking frame transport

Commit: `a957f1fba420`

**Intent and problem:** Carry complete SDK frames through a reserved SEGGER RTT up-channel without waiting or truncating a frame.

**What changed:** Added versioned RTT configuration, one-time dedicated static ring ownership, application-port binding and fake/core conformance test. Pinned external SEGGER V8.58.0 dependency and taught repository checks its external header.

**Design rationale and trade-offs:** Official WriteSkipNoLock returns a boolean complete-copy result. A dedicated exclusive writer permits the payload copy outside the SDK mask; a full ring preserves exact SDK retry bytes. Configuration cannot erase unread data after success. No new task, heap, protocol or network stack; upstream source stays external.

**Validation:** TDD missing source RED, focused RTT conformance passed and full minimal native39/39 passed. Real upstream host execution and seven Arm links8/8 passed. Independent initial and expanded spec/code-quality reviews PASS. Repository preservation/path checks and whitespace pass. Physical probe/cache/timing evidence remains open.

**References:** Approved A6-2; official SEGGER RTT commit4d8feab3150f86f37a9d323ddc88d6cdf5673072 RTT/SEGGER_RTT.c WriteSkipNoLock and LICENSE.md; SDK port ownership and transfer.c.

## 152. test(rtt): exercise pinned source across seven cores

Commit: `f75446ef8713`

**Intent and problem:** Verify the adapter against the real SEGGER implementation rather than only an API fake, including the Cortex-M range requested by the user.

**What changed:** Added actual-source host exact-fit/full-ring/repeated-BUSY/wrap execution and real SDK/adapter/upstream links for M0/M0+/M3/M4/M7/M23/M33. CI explicitly provisions the exact dependency and runs the matrix. Allocation coverage now includes the RTT helper with a regression that detects an injected allocation there.

**Design rationale and trade-offs:** The host fixture advances only probe read offsets and checks exact ring bytes/core counters. Arm links reference the actual implementation with consistent RTT_USE_ASM=0, correct CPU/ABI package guards and external Config include. Windows simulation lock functions exist only in the single-threaded host fixture. These checks establish compiled compatibility, not every-chip or physical capture certification.

**Validation:** Actual pinned source8/8 tests passed in12.10seconds;26 resource/audit tests pass; source scan23files/0call-like allocation findings. Independent delta review PASS/PASS. Remote CI configured but not run; absent dependency is an explicit skip.

**References:** User request for Cortex-M family coverage; dependencies.lock.json, upstream pinned source/Config defaults, tests/integration/rtt/consumer.c and tools/audit_allocations.py scope policy.

## 153. docs(rtt): explain ownership and verified coverage

Commit: `d2e7d1924d89`

**Intent and problem:** Make RTT integration and current transport completion status clear without overstating MCU or hardware support.

**What changed:** Documented external source/license provisioning, application binding, static ring lifetime, exclusive channel and init rules, nonblocking completion semantics, costs, test commands and open physical capture gate. Progress now distinguishes A6-1/A6-2/A6-3 and reports the expanded actual-source matrix.

**Design rationale and trade-offs:** A successful target-memory copy is weaker than host delivery. Separating CPU link coverage from vendor peripheral and board evidence gives users an honest integration boundary while keeping the portable recorder reusable.

**Validation:** Documentation links passed repository checks;39native/8upstream/26resource results recorded at this integration. Independent RTT initial and delta reviews pass.

**References:** docs/guides/rtt.md; approved A6-2; official pinned SEGGER source and license; user questions about supported Cortex-M MCUs.

## 154. feat(uart): retain DMA spans until confirmed quiescence

Commit: `56ee1fa66bee`

**Intent and problem:** Replace per-byte UART servicing with a bounded F401 DMA helper while preserving immutable accepted frame ownership.

**What changed:** Added exact-target USART2/DMA1stream6channel4 helper, SRAM/length checks, explicit IRQ/service/cancel APIs and core-backed register tests. Reader ownership persists until EN reads zero; success waits UART TC, failure is counted after quiescence. Sampled W1C flags and post-disable error observation preserve late errors; idle TC survives zero-byte cancel/error.

**Design rationale and trade-offs:** The existing core frame queue remains the sole owner; no duplicate transport queue is introduced. Every service/IRQ step is bounded, with no disable-wait spin. COMPLETING serializes core notification outside the state lock. A stuck reader keeps the buffer owned indefinitely rather than granting unsafe reuse. TC relies on the documented SR-read/DR-write behavior; accepted partial bytes cannot be rolled back.

**Validation:** TDD missing source RED, targeted zero-byte/late-error regressions reproduced before fixes. Native UART3/3 and full minimal41/41 passed; strict actual pinned Arm M4 compile and F401 complete firmware link passed. Independent review required two fixes, scoped re-review marks both ADDRESSED with spec/quality PASS. Physical DMA/timing remains open.

**References:** Approved A6-1; ST RM0368 rev6 DMA9.3.13-17/USART19.3.2; pinned ST stm32f401xe.h; existing core/transfer.c; docs/guides/uart-dma.md.

## 155. refactor(example): service F401 UART through DMA

Commit: `a25b6f85ad74`

**Intent and problem:** Exercise the modern DMA backend from the existing reference application without a mandatory telemetry task.

**What changed:** F401 explicitly enables its DMA clock/IRQ, forwards both hardware handlers and port TX, and services bounded progress each existing task iteration. Common board service contract has a no-op on the still-unsupported MSPM0 physical backend. Removed the old per-byte F401 transmitter.

**Design rationale and trade-offs:** Peripheral resources and global IRQ definitions stay application-owned. Repeated service is necessary when hardware EN clearing is delayed; stopping recording does not cancel a live driver. Keep the second vendor honest rather than acknowledging bytes with no transport.

**Validation:** Fresh actual pinned F401 ELF/BIN/map text/data/bss9940/16/5048 and MSPM09060/12/5040 linked. These whole-image sizes include kernel/application/stacks and are not SDK incremental cost. No flashing or physical capture.

**References:** examples/stm32f401re/{board.c,CMakeLists.txt}; examples/common/main.c; pinned dependencies.lock.json and ST RM0368 resource mapping.

## 156. test(audit): include modern UART DMA source coverage

Commit: `95f725f37f15`

**Intent and problem:** Keep allocation-source evidence explicit when a supported transport source root is added.

**What changed:** Included sdk/ports/stm32f4 in modern source enumeration and updated missing-root coverage expectations.

**Design rationale and trade-offs:** An allocation audit must state which source families it scanned. This remains supplemental lexical evidence and does not claim third-party or runtime allocation proof.

**Validation:** 26 resource/audit tests pass; current scan24sourcefiles/0call-like allocation findings; repository394originalpaths/262immutablefiles passes.

**References:** tools/audit_allocations.py explicit roots and tests/cli/test_resource_tools.py; A1-3 audit attribution contract.

## 157. docs(uart): explain cancellation and open physical gates

Commit: `fa2fe0921925`

**Intent and problem:** Make UART source lifetime and required application service explicit and provide a reproducible hardware validation procedure.

**What changed:** Added F401 DMA guide, physical capture checklist and current progress. Documented exact resources, SRAM range, bounded steps, late-error/TC semantics, no implicit cancellation and separate delivery/performance evidence.

**Design rationale and trade-offs:** DMA disable is asynchronous, so an application must continue service and preserve storage while BUSY. A host reconnect cannot undo already transmitted bytes, and UART completion cannot certify host receipt.

**Validation:** Native41/41, UART3/3, resource26/26 and real F401/MSPM0 links recorded; independent fix review PASS/PASS; links/repository preservation and whitespace checks pass.

**References:** ST RM0368, UM1724 and pinned device sources linked in docs/guides/uart-dma.md; approved A6-1 and capture guide.

## 158. docs(evidence): record UART DMA reference build identity

Commit: `604ef5e6a937`

**Intent and problem:** Tie the new DMA reference images to exact source, compiler, dependency and output identities for later physical validation.

**What changed:** Added immutable dated receipt for actual F401/MSPM0 ELF/BIN/map hashes, GNU build IDs, whole-image sizes and stable owned input hashes atfa2fe09.

**Design rationale and trade-offs:** A successful build should be traceable without treating it as hardware evidence. The receipt explicitly excludes measured incremental resources, timing and capture; prior dated receipts remain historical and untouched.

**Validation:** Both incremental reference builds passed with unchanged input hashes; firmware/SDK/compiler/dependency identity and artifact hashes recorded. No board execution or automatic flash.

**References:** evidence/portable-sdk/builds/2026-11-09-a6-uart-dma.json; docs/guides/uart-dma.md; dependencies.lock.json.

## 159. docs(spi): freeze controller-to-capture-peer link contract

Commit: `4e6716dc0162`

**Intent and problem:** Define reservation, wire bytes and peer acceptance before implementing the SPI communication path.

**What changed:** Specified CS-bounded length/raw-frame/CRC framing, READY reservation and fresh DONE/ACCEPT handshake, asynchronous driver ownership, bounded deadlines/cancel quiescence, fixed peer FIFO and unchanged raw exports.

**Design rationale and trade-offs:** A DMA completion cannot establish peer acceptance. Separate reservation and result signals allow full-peer BUSY before acceptance and observable post-accept failures. The link carries opaque frames so transport does not duplicate inner protocol selection/decoding. Missing ACK yields unknown delivery rather than automatic duplicate retry. Physical pins/timing are deliberately pending reviewed bindings and execution.

**Validation:** Read-only source/PRD preflight established compatible controller/peer roles and ownership hazards. This commit freezes the contract only; no SPI implementation or hardware result is claimed.

**References:** Approved A6-3 and PRD SPI readiness requirement; docs/protocol/spi-link.md; existing SDK transfer ownership and capture contracts.

## 160. feat(spi): validate bounded capture-peer transactions

Commit: `c054f35b10b2`

**Intent and problem:** Implement the receiver side of the frozen SPI link without publishing partial or malformed raw frames.

**What changed:** Added incremental CRC16 and fixed two-slot capture peer with exact CS length validation, reserved capacity, saturating counters and token-checked immutable export. Added malformed/truncated/full-FIFO/export retry and concurrent receive/export regression tests.

**Design rationale and trade-offs:** The peer writes directly into a free reserved slot and publishes only on complete length/CRC success; finishing a transaction does not copy a frame. Export failure preserves the slot until a later complete delivery attempt. Caller serialization and quiescent initialization are explicit, and physical READY additionally requires the actual receiver to be armed.

**Validation:** TDD missing wire source RED; native SPI fixture passes and full native42/42 passed. Strict peer/wire compilation14objects and fixture links across seven Cortex-M cores passed; maximum65535capacity M4 compile passed; actual WSL ASan/UBSan fixture passed. Independent scoped spec/quality review PASS. Controller and board/hardware work remain pending.

**References:** Approved A6-3; docs/protocol/spi-link.md frozen version1; SDK status/ownership conventions. CRC16 uses published CCITT-FALSE parameters and0x29b1 check vector.

## 161. docs(spi): state peer export and integration boundaries

Commit: `be0558a479c5`

**Intent and problem:** Explain safe use and current completion scope of the portable SPI peer core.

**What changed:** Documented board serialization, CS/READY/DONE publication, FIFO/export lifetime and reset requirements, failure retry and open board/controller gates. Added SPI source to allocation coverage with an injected-allocation regression and updated progress.

**Design rationale and trade-offs:** A parser core is useful independently but is not complete board firmware. Explicit scope and source coverage prevent claiming peripheral initialization or hardware delivery from portable software tests.

**Validation:** 26 resource/audit tests and repository preservation/path/graph checks pass. Native42/42 and scoped peer review pass. No physical target firmware or capture has executed.

**References:** examples/spi_receiver/README.md; docs/protocol/spi-link.md; tools/audit_allocations.py explicit source roots.

## 162. fix(host): recover health intervals without events

Commit: `fb4b49cf29b6`

**Intent and problem:** Let a health-only stream establish CPU intervals without requiring scheduler/event traffic.

**What changed:** Added independent health anchors and invalidation after transport/context loss.

**Design rationale and trade-offs:** A health bundle must work independently of trace events. Later review tightened fresh BUILD/MAP replay; this first commit is part of that reviewed sequence, not the final recovery rule.

**Validation:** Health-only host regression failed before the change; host tests passed. See subsequent fresh-context regression fixes.

**References:** host/cli/src/rtostwin_cli/state.py; frozen v2 HEALTH schema.

## 163. feat(sdk): bound health counter interval arithmetic

Commit: `5cc3e8ac9681`

**Intent and problem:** Derive interval CPU/runtime values only when counter evidence is compatible.

**What changed:** Added bounded 32/64-bit delta arithmetic with epoch/width/rate/idle/skew and representability checks.

**Design rationale and trade-offs:** Unsigned subtraction alone cannot distinguish reset or missed wraps. The provider declares epoch and maximum advance; invalid intervals remain unknown, and valid task/idle deltas share lifetime baselines.

**Validation:** Focused wrap/reset/rate/idle/overflow arithmetic regressions passed; actual Arm compilation exercised both counter widths.

**References:** sdk/src/health/runtime.c; PRD A5 interval semantics.

## 164. feat(sdk): bound static stack fill scanning

Commit: `9e4b02b67795`

**Intent and problem:** Make optional fill-pattern watermark work incremental rather than scan whole stacks in a recording hook.

**What changed:** Added caller-owned static-range scanner limited to64words per step with generation validation and explicit partial progress.

**Design rationale and trade-offs:** Static storage must remain allocated through service quiescence; identity checks cannot make freed dynamic stack memory safe. Observed fill is evidence of high-water use, not an overflow proof.

**Validation:** Focused scan limits, prefix, invalid range and generation tests passed. Later provider-context fix restarts partial scans across pauses/epochs.

**References:** sdk/src/health/stack.c; pinned FreeRTOS11.1 stack fill conventions.

## 165. feat(sdk): sample and stream bounded health snapshots

Commit: `2fc187ede5ed`

**Intent and problem:** Connect independent health schedules, coherent sources and real wire output through the existing SDK.

**What changed:** Added ABI1 source/config, one optional callback per nonzero poll, independent sample/enumeration/watermark periods, immutable HEALTH chunks and health profile. Added known-task FreeRTOS runtime/static-stack provider.

**Design rationale and trade-offs:** Reuse the frame queue and object dictionary; no parallel recorder or required task. Callbacks run outside the SDK mask, runtime lacks fake current-task precision, and hardware/heap fields are unknown without actual evidence. Default expensive watermark work stays off.

**Validation:** Focused producer/schedule/provider tests and actual pinned kernel headers passed; real C-to-host integration follows separately. Review corrections later in this sequence are required for final behavior.

**References:** sdk/include/rtostwin/health.h; sdk/src/health/health.c; pinned FreeRTOS11.1 tasks.c and frozen v2 HEALTH24+16/task.

## 166. fix(freertos): initialize watermark scan candidate

Commit: `5fd35d1a5e70`

**Intent and problem:** Keep optimized target compilation defined on every candidate-selection path.

**What changed:** Initialized the provider scan candidate before the bounded selection loop.

**Design rationale and trade-offs:** Explicit initialization satisfies real optimized Arm dataflow analysis and avoids relying on an inferred path assumption.

**Validation:** Strict pinned Arm compile passed after the warning correction.

**References:** sdk/adapters/freertos/src/health.c; Arm GNU13.3.1 diagnostic.

## 167. feat(cli): package and inspect health profiles

Commit: `3cc066c36fde`

**Intent and problem:** Expose actual compiled health support through CLI/package metadata and guarded headers.

**What changed:** Added health profile/category validation, build selection and versioned canonical health-header inspection while preserving the old worker-enabled rule.

**Design rationale and trade-offs:** Content hashes alone cannot validate a rehashed weakened guard. Known complete header contracts and actual defined archive symbols bind the selected feature; old minimal exceptions stay narrow.

**Validation:** Profile/header/archive tampering and actual installed Arm worker+health consumer passed. Parent also built a real old worker-v1 package from675f050 and the new inspector accepted it unchanged.

**References:** host/cli/src/rtostwin_cli/{config,build,manifest}.py; schema1/SDK0.2.0 contract.

## 168. test(audit): cover health source roots

Commit: `a83ce7a6cd3c`

**Intent and problem:** Include optional health modules in explicit allocation-source coverage.

**What changed:** Added health source root and its missing-root/selection regression; integrated with new RTT/UART/SPI roots without losing any.

**Design rationale and trade-offs:** Coverage must name supported source families; a source scan remains supplemental and does not certify indirect calls or third-party/runtime behavior.

**Validation:** Resource/audit tests pass with source selection and injected allocations; current integrated audit is rerun at the health gate.

**References:** tools/audit_allocations.py; tests/cli/test_resource_tools.py.

## 169. test(health): replay producer frames through host

Commit: `4a2f220dc2b8`

**Intent and problem:** Prove the actual C producer and common host agree on health-only recovery.

**What changed:** Added real producer fixtures at frame sizes54/128, host decoding after a dropped frame, and integration guidance.

**Design rationale and trade-offs:** Wire goldens and isolated fake callbacks are insufficient for end-to-end schema/transaction correctness. Preserve raw bytes and recover without pretending lost intervals were observed.

**Validation:** Two actual C-to-Python recovery fixtures passed; no board/kernel execution is inferred.

**References:** tests/integration/health_producer.c; tests/integration/test_health_recovery.py; frozen v2 schemas.

## 170. fix(freertos): invalidate health provider on new session

Commit: `5bb2ee9b37b5`

**Intent and problem:** Prevent a registered provider from reading task handles belonging to a previous SDK session.

**What changed:** Bound provider registration to SDK session and reject stale sources before accessing saved handles/ranges.

**Design rationale and trade-offs:** Kernel handle addresses can remain plausible after a session change. A lifetime boundary must invalidate the source rather than reuse old identities.

**Validation:** Session turnover/provider regression passed; scoped review later added a direct stale-source-before-read regression.

**References:** sdk/adapters/freertos/src/health.c; core session lifecycle.

## 171. fix(sdk): expose stateless health feature-off status

Commit: `d92e08f9fee2`

**Intent and problem:** Allow public health calls in minimal/disabled consumers without pulling optional storage or ports.

**What changed:** Added feature-off configure/context API stubs and tests.

**Design rationale and trade-offs:** Unavailable features report UNSUPPORTED and a zero context token. A stub must not silently allocate caches, create tasks or pretend measurements exist.

**Validation:** Feature-off native test and disabled/minimal actual profile links passed.

**References:** sdk/src/health/disabled.c; profiles compile-out contract.

## 172. fix(sdk): reject inconsistent health intervals

Commit: `baa1852e309e`

**Intent and problem:** Suppress plausible but contradictory runtime snapshots and preserve immutable retries.

**What changed:** Validated malformed counts/flags/lifetimes and bounded aggregate deltas; covered slow-backend retry behavior.

**Design rationale and trade-offs:** A source callback is an evidence boundary. Unknown or internally inconsistent values must not become valid CPU percentages, while already queued frame bytes remain unchanged.

**Validation:** Malformed snapshot, lifetime, interval and frozen-retry tests passed.

**References:** sdk/src/health/{health,runtime}.c; tests/unit/test_health_capture.c.

## 173. fix(freertos): validate runtime counter width

Commit: `5a74aa083d1a`

**Intent and problem:** Match the provider declaration to the actual kernel counter type.

**What changed:** Reject mismatched32/64-bit declarations and compile against pinned runtime-stats type variants.

**Design rationale and trade-offs:** A width mismatch changes wrap arithmetic even if the same numeric snapshot seems valid. The ABI must describe the actual counter representation.

**Validation:** Actual pinned FreeRTOS tasks/queue/category variants and32/64runtime-source compiles passed.

**References:** configRUN_TIME_COUNTER_TYPE and FreeRTOS11.1 public runtime APIs.

## 174. test(sdk): select event suites by category

Commit: `eb43006a0715`

**Intent and problem:** Run health-only verification without asking filtered application events to behave as enabled trace.

**What changed:** Conditionally disabled seven suites that specifically exercise application recording budgets when category1 is absent.

**Design rationale and trade-offs:** Keep those suites active in minimal/trace and retain health/provider/core transport checks in health-only mode. This changes test applicability, not feature behavior.

**Validation:** Minimal event suites passed; health-only focused suites passed with explicit disabled test accounting.

**References:** tests/unit/CMakeLists.txt category selection; RTOSTWIN_CATEGORY_APPLICATION.

## 175. fix(sdk): invalidate stale health on context changes

Commit: `f9e8a6abc032`

**Intent and problem:** Stop cached runtime/watermark evidence from surviving incompatible clock/source/lifetime contexts.

**What changed:** Invalidate pending unencoded health and cache stamps on epoch, rate, width and idle identity changes.

**Design rationale and trade-offs:** READY/IN_FLIGHT bytes stay immutable; unencoded evidence can be discarded when its context is no longer current. The later provider generation fix also restarts partial source scans.

**Validation:** Context-change and pending-body regressions failed before fix and passed afterward.

**References:** sdk/src/health/health.c; clock epoch/pause lifecycle.

## 176. test(sdk): cover enabled health profile selection

Commit: `043018538b3b`

**Intent and problem:** Replace obsolete tests expecting health to be unavailable now that the real bundle exists.

**What changed:** Assert enabled health/default category selection and continue rejecting unavailable flight/reserved bits.

**Design rationale and trade-offs:** Tests must distinguish an implemented bundle from a future profile without weakening unknown-setting diagnostics.

**Validation:** Focused profile selection9/9 passed; full pre-review checkpoint403Python tests passed with1Windows privilege skip.

**References:** tests/integration/test_profile_selection.py; CLI configuration validation.

## 177. fix(host): require fresh health context after loss

Commit: `864ba3a0855a`

**Intent and problem:** Prevent SESSION alone from reviving stale object/build context after CRC loss or a dropped map.

**What changed:** Track fresh SESSION, complete BUILD and complete MAP independently; identical transaction replay requires all verified chunks before health trust returns. Added gap/CRC/LOSS/epoch/lost-map and partial replay regressions.

**Design rationale and trade-offs:** Retained objects are useful historical evidence, not proof of the current map. Health recovers only after fresh context and two healthy anchors; existing conservative event/schedule recovery stays intact.

**Validation:** RED reproduced SESSION-only false recovery; targeted state/recovery/package41tests passed after both fixes. Independent scoped re-review marks finding ADDRESSED and spec/quality PASS.

**References:** host/cli/src/rtostwin_cli/state.py; A5-2 fresh-context requirement and v2 atomic replay.

## 178. fix(freertos): restart scans after health context breaks

Commit: `b7628aa083f3`

**Intent and problem:** Prevent partial stack scans and saved source handles from crossing health epoch/pause/session invalidation.

**What changed:** Added nonzero context-generation query, pre/post-step validation and restart, real130word scan epoch/pause regression, stale-session-before-read test and canonical health-header rulev3.

**Design rationale and trade-offs:** A new timestamp cannot make old prefix reads fresh. Restarting on a context generation change preserves bounded64word steps and consistent evidence. Feature-off generation stays zero and old worker-v1 packages remain accepted under their exact rule.

**Validation:** Actual multi-step provider2/2, focused health4/4 and feature-off1/1 passed. Targeted Python/Arm41tests passed; independent scoped re-review marks both original findings addressed with no new blockers.

**References:** sdk/adapters/freertos/src/health.c; rtostwin_health_context_generation; host canonical header rulev3.

## 179. test(uplink): respect health-only event filtering

Commit: `92c59d6a5082`

**Intent and problem:** Keep transport conformance applicable when a selected health-only profile deliberately filters application events.

**What changed:** Assert NOT_READY for unknown-clock application recording only when that category is compiled; assert successful filtering otherwise. All ownership/refusal/deferred completion checks remain enabled in both profiles.

**Design rationale and trade-offs:** Filtering is intentional and is not recorder failure. Disabling the entire uplink suite would lose useful transport coverage, so only the category-dependent expectation changes.

**Validation:** Health-only uplink initially failed the old application-event expectation; both health and minimal focused selections now pass2/2. Full minimal45/45 and health42applicable suites pass;7application-only health suites remain explicitly disabled.

**References:** tests/unit/test_uplink.c; recorder.c filtering contract; approved A5 profile/category behavior.

## 180. docs(health): record integrated software gate and resource limits

Commit: `8279a6f7dcde`

**Intent and problem:** Make the completed health software behavior and its validation traceable without claiming hardware or minimal-profile budgets for optional features.

**What changed:** Updated progress for real health profiles, bounded provider/scheduling, reviewed loss/epoch recovery and existing-worker compatibility. Added unlinked object/compiler-frame evidence with exact source hashes and explicit measurement limits. Prior17health commit explanations are recorded individually in the ledger.

**Design rationale and trade-offs:** Separate runtime data freshness, feature availability and hardware proof. Static caches and per-function compiler frames are useful engineering evidence but do not establish total measured stack or physical CPU/mask budgets. Minimal and disabled compile-out remain verified independently.

**Validation:** Combined408Python passes/9skips plus separate8actualRTTpasses; minimal45/45,trace31=53/53,health42applicablepasses+7disabled,disabled13/13,legacy11/11,bridge79/79. SevenArm archive/install/consumer links, unchanged minimal5358/4906flash968static and8WSLsanitizers pass. Independent health review fixes2/2addressed,spec/qualityPASS. Repository preservation/graph/links and whitespace checks pass. No physical hardware/remoteCI execution.

**References:** docs/reports/portable-sdk-progress.md; evidence/portable-sdk/builds/2026-11-09-a5-health-compiler.json; approved A5-2 and frozen v2 HEALTH; pinned FreeRTOS11.1 public counter behavior.

## 181. docs(flight): define recorder integration and export invariants

Commit: `9f11b4e67b9f`

**Intent and problem:** Settle flight capture semantics before modifying the existing recorder and frame ownership paths.

**What changed:** Specified profile4, shared-ring overwrite/trim accounting, reserved trigger event0x4001, bounded post window, immutable cursor export and rearm exclusion for service/READY/DMA. Kept optional panic retention separate.

**Design rationale and trade-offs:** Reuse working ring/epoch/frame storage rather than introduce a parallel recorder. The frozen v2 event table requires trigger arg1 to be its record sequence; post target belongs in the existing TRIGGER summary, correcting the earlier private preflight suggestion. Stop/resume preserves the capture and unobservable old clock frequencies remain unknown.

**Validation:** Contract checked against current recorder, poll/service guard, transfer queue and frozen v2 trigger/event schema. This commit is design only; flight profile remains unavailable until implementation and verification.

**References:** docs/design/flight-recording-contract.md; approved A7-1; docs/protocol/v2.md; sdk/src/{recording,core,protocol} current ownership relationships.

## 182. feat(sdk): define stateless flight capture API boundary

Commit: `70587e44bc5d`

**Intent and problem:** Expose explicit trigger/rearm/state APIs while keeping unavailable profiles honest and free of flight storage.

**What changed:** Added public flight types and contracts, feature-off UNSUPPORTED implementations and direct-call tests. Default SDK builds include only the stateless flight stub.

**Design rationale and trade-offs:** An API boundary can land separately from the recorder behavior without advertising a working flight mode. Queries validate null output, and default profiles gain no mutable capture state or implicit task/port dependency.

**Validation:** Feature-off test passed within the46/46 minimal native gate; linked disabled/minimal profile verification retains zero flight state and unchanged minimal5358/4906flash968static. Active flight implementation is staged in the next coherent behavior change.

**References:** sdk/include/rtostwin/flight.h; approved A7-1; docs/design/flight-recording-contract.md.

## 183. feat(flight): freeze and export triggered recorder windows

Commit: `0b93be02239c`

**Intent and problem:** Retain recent events, capture a bounded post-trigger window and export it without mutating the shared recorder snapshot or reusing owned frames.

**What changed:** Enabled manual-CMake profile4 with shared-ring overwrite/trim accounting, trigger0x4001, post quota, immutable export cursor and frozen/terminal summaries. Rearm excludes active service, READY/owned spans and pending failure evidence. Added capacity/boundary/health and asynchronous failed-export regressions. Versioned canonical config acceptance preserves existing worker/health package inspection; CLI selection follows separately.

**Design rationale and trade-offs:** Use the existing ring/epoch/frame arrays. Trigger trimming is O(1), intentional evictions are separate from recorder loss, and post quota counts only successful eligible records. Frozen snapshots remain intact through BUSY/DMA. Failure clears LOSS suppression and invalidates a terminal marker, so rearm cannot hide an asynchronous failed event/LOSS/terminal frame. No automatic event resend or host-delivery claim.

**Validation:** Missing-profile and positive configuration RED cases recorded. Native flight3/3 with masks1/31, capacity1 health boundary, actual C-to-host5fixtures and7Arm producer links pass; WSL ASan/UBSan flight fixture passes. Independent review finding1/1 ADDRESSED with scoped spec/qualityPASS. Minimal46/46 and unchanged5358/4906flash968static resource checks passed; physical timing/stack/capture remains open.

**References:** Approved A7-1; docs/design/flight-recording-contract.md; frozen v2 event0x4001/TRIGGER schema; sdk/src/recording and core transfer ownership. No external implementation copied.

## 184. feat(cli): build and verify flight capture packages

Commit: `9e1cfb8c73e1`

**Intent and problem:** Expose the implemented flight bundle through existing offline CLI builds and prove its exported bytes through the common host path.

**What changed:** Added flight configuration/fingerprint selection, strict known-category validation and actual package/consumer tests. Added raw C frozen and failed-export fixtures at54/128byte frames with mixed/evicted epochs and repeated captures. Rehashed missing/inactive headers and feature-off archive replacement are rejected.

**Design rationale and trade-offs:** Archive profile identity, complete generated guards and real defined flight functions must agree. Old worker/health canonical variants remain deliberately accepted. Host fixtures verify actual C windows and loss/terminal order instead of only testing a parallel encoder. Raw old ticks retain unknown clock context.

**Validation:** 78config/manifest/profile tests passed; actual profile build/replay22passed1Windows privilege skip, flight+worker17passed and health/flight worker+health Arm consumers2passed. Real C-to-host final5fixtures pass including failed last event with LOSS before terminal and no duplicate resend. These are software, not hardware, results.

**References:** host/cli/src/rtostwin_cli/config.py and manifest canonicalV4; tests/integration/flight*; approved A3/A7 and frozen v2 schema.

## 185. feat(spi): add bounded controller transport

Commit: `6f60b9ae4c35`

**Intent and problem:** Complete the portable controller half of the reserved-slot SPI capture link.

**What changed:** Added versioned application callbacks, three immutable length/frame/CRC segments, fresh READY/DONE handshake and bounded asynchronous service with completion tokens.

**Design rationale and trade-offs:** Peer capacity is reserved before SDK acceptance. Driver completion only proves reader/shifter quiescence; fresh peer DONE/ACCEPT determines local peer acceptance. Callbacks execute outside the SDK mask and no recorder queue or network stack is added.

**Validation:** Missing-header RED, focused native controller/core/peer tests pass; strict seven-Cortex-M compile/link probes pass. Independent scoped spec and code quality review PASS. Physical board bindings remain pending.

**References:** docs/protocol/spi-link.md version1; sdk/ports/spi/controller.c and public spi.h; existing SDK transfer ownership.

## 186. test(spi): exercise peer capture through host

Commit: `31a96d3550b8`

**Intent and problem:** Verify actual SDK frames reach the real peer parser and common host capture decoder.

**What changed:** Added core-to-controller-to-peer raw export fixture and host validation, plus application binding/service guide.

**Design rationale and trade-offs:** A DMA callback or fake success cannot establish correct length/CRC/frame preservation. The fixture checks the actual inner stream, stop/init ownership and absence of driver work from recording hooks.

**Validation:** Host capture fixture1/1 and focused CTest passed. Main integrated native49/49 also passes; full combined Python gate is recorded at the integration checkpoint. No physical capture or timing evidence.

**References:** tests/integration/spi_controller_capture.c and test_spi_capture.py; docs/guides/spi-controller.md.

## 187. test(spi): cover adversarial ownership and fencing

Commit: `6edb961b01a8`

**Intent and problem:** Exercise transfer races and refusals that a happy-path peer capture cannot cover.

**What changed:** Added stale DONE, delayed peer result, late/duplicate tokens, inline refusal contradiction, callback reentry, stuck cancellation, clock failure/rollback, exhaustion and exact core failure accounting regressions.

**Design rationale and trade-offs:** Timeouts never authorize source reuse while a driver still owns segments. An accepted frame may have reached the peer before its result was lost, so failure stays explicit and no automatic accepted-frame resend is invented.

**Validation:** Final focused native3/3 and host1/1 passed; independent review PASS/PASS with no blockers. Phase-specific physical fault/reset/timing evidence remains open.

**References:** tests/unit/test_spi_controller.c and test_spi_exhaustion.c; approved A6-3 ownership/backpressure contract.

## 188. docs(flight): record reviewed capture and SPI integration gates

Commit: `6fa0f26e8022`

**Intent and problem:** Explain flight use, record all SPI commits individually and distinguish implemented portable software from pending board/reset evidence.

**What changed:** Added flight guide and profile documentation, updated task-level progress for all five profiles/flight/SPI, and backfilled the three controller commit explanations. Recorded combined local gates and separate physical/reference-board work.

**Design rationale and trade-offs:** Exported records and terminal markers describe local serialization/resolution rather than host delivery. Keep intentional overwrites, failed transfers, missing context and actual hardware proof separate. Retention and reports remain explicit pending tasks.

**Validation:** Combined430Python passes/1privilege skip; minimal49,trace+health57,disabled14,flight+health14native; legacy11,bridge79;7defaultArm links,8baselineWSLsanitizers; flight-specific5actualhostfixtures/7Armproducerlinks/ASan and scopedreviewfix1/1addressed. Repository preservation/graph/links and whitespace checks pass.

**References:** docs/guides/flight-recording.md and spi-controller.md; approved A5/A6/A7; frozen v2 schemas and SPI link contract.

## 189. feat(cli): resolve fault symbols only for matching firmware

Commit: `95298e616648`

**Intent and problem:** Keep raw fault addresses authoritative until the supplied application ELF has the exact known firmware identity from retained evidence.

**What changed:** Add bounded GNU readelf execution, ELF32 Arm validation, unique 20-byte application build-ID matching and before/after ELF hashing. Resolve defined nonzero-size function ranges with Thumb-bit normalization; preserve exact aliases and reject ambiguous overlaps. Add actual pinned-Arm ELF match/mismatch, absent/unknown identity and malformed-input tests.

**Design rationale and trade-offs:** An SDK archive ID identifies reusable library code and cannot authorize application PC/LR names. GNU build IDs are identifiers rather than signatures or file checksums; a separate SHA-256 records the inspected ELF. Shell-free argument arrays and bounded output/time avoid treating a capture as an instruction. Raw addresses remain usable when symbols are unavailable. Ruling: matching applies to a known application ID, never a guessed nearest symbol; the cost is unresolved names when trustworthy identity or function ranges are absent.

**Validation:** Actual Arm GCC 13.3.Rel1 produced linked ELF fixtures with explicit GNU build IDs, including paths with spaces. The analysis/symbol/regression suite passed 25 tests after test repartition. Independent core review found one capture-provenance gap in the decoder, corrected by a fresh fixer; scoped re-review reports spec PASS and quality PASS. No physical fault execution is claimed.

**References:** A7-3 and frozen docs/protocol/v2.md PANIC identity; https://sourceware.org/binutils/docs/ld/Options.html ; https://sourceware.org/binutils/docs/binutils/readelf.html ; private analysis-review.md and analysis-fix.diff. No third-party implementation was copied.

## 190. feat(cli): decode captures with bounded recovery evidence

Commit: `a83b3fcfcc1d`

**Intent and problem:** Turn retained raw v2 bytes into deterministic offline evidence without replacing the existing protocol recovery implementation.

**What changed:** Reuse decode_stream and SessionState for bounded frame parsing and atomic metadata/PANIC reassembly. Retain raw hashes, events, supported registers, panic bytes, session/build context and separate loss observations. Expose read-only context properties. Count abandoned partial transactions, keep application arguments separate from object IDs, and retain bounded capture stop/read-error provenance as unverified claims.

**Design rationale and trade-offs:** A second protocol parser would drift from the frozen wire and recovery semantics. Offline bytes lack arrival timestamps, so the deterministic replay clock cannot verify live TTL, while transaction and memory bounds remain enforced. Unknown map/clock/fault fields stay unknown. Ruling: exceeding collection bounds is an explicit error rather than silent truncation; users can raise the declared limits. Frame/record breaks and cumulative device counters are not added together. A fresh fixer addressed the review finding that incomplete capture messages were being discarded.

**Validation:** Analysis/symbol/report/Perfetto/command regression suite: 25 passed, including an actual Arm ELF authorized/mismatched PANIC path, lost maps, CRC gaps, partial PANIC, interrupted metadata, bundle hash and failed source provenance. Initial regression tests exposed missing abandoned-transaction counting and incorrect application-value labels, then passed after fixes. Review round1/5: 1 addressed, 0 open; spec PASS and quality PASS. Existing native CTest49/49, legacy11/11, bridge79/79 and repository preservation checks also passed.

**References:** A7-3; docs/protocol/v2.md; host/cli/src/rtostwin_cli/wire.py and state.py; private analysis-review.md and analysis-fix.diff. Existing capture.py metadata is the source-error shape authority.

## 191. feat(cli): render offline reports to exclusive new files

Commit: `413b1d8e038c`

**Intent and problem:** Make raw capture evidence readable while protecting existing output and keeping missing context explicit.

**What changed:** Render deterministic plain-text provenance, frame/record discontinuities, device LOSS observations, supported raw registers and identity-gated PC/LR names. Display source error and stop information as unverified bundle claims. Publish completed UTF-8 files using same-directory temporary storage, fsync and an exclusive hard link.

**Design rationale and trade-offs:** A check-then-replace write could destroy a user file created between the check and publication. An exclusive link publishes complete content without replacement; filesystems lacking this operation fail explicitly. Reports label unsupported registers unknown and distinguish counts of discontinuities from exact missing-event totals. They do not calculate a current CPU percentage from cumulative or invalid health values.

**Validation:** Report and command regressions in the 25-passing analysis suite verify deterministic text, preserved raw PC/LR, incomplete source messages, existing-file preservation and successful new output with spaces. Independent review and scoped provenance re-review passed. No network or GUI is required.

**References:** A7-3 reporting contract; docs/protocol/v2.md validity bits and LOSS schema; Python os.link/fsync and tempfile primitives; private analysis-review.md.

## 192. feat(cli): export independent clock domains for Perfetto

Commit: `80d4b2f4e86e`

**Intent and problem:** Allow existing captures to be inspected in Perfetto without inventing task durations or synchronization across device clock domains.

**What changed:** Emit standard Chrome Trace Event JSON instants and process metadata. Rebase each session/epoch/frequency domain independently, start another domain on timestamp rollback, preserve exact raw ticks as strings and count omissions for unknown or unrepresentable timing.

**Design rationale and trade-offs:** Basic instant observations have a narrower and defensible meaning than scheduler duration bars reconstructed across loss. Integer microseconds avoid JSON floating-point range errors, with explicit downward rounding and exact ticks retained. Ruling: cross-domain alignment remains unavailable; a shared visual zero is not physical simultaneity. Unsupported times are counted and remain accessible in decode output instead of being plotted at a fabricated position.

**Validation:** The 25-passing analysis suite includes standard JSON serialization, all-instant mapping, missing-clock omission, rollback/epoch domain separation and integer-range omission. Independent core review found no Perfetto defect. The GUI importer has not been exercised or opened by this work.

**References:** A7-3; https://perfetto.dev/docs/getting-started/other-formats ; https://perfetto.dev/docs/faq ; docs/guides/offline-analysis.md mapping. No Perfetto dependency or copied implementation is introduced.

## 193. feat(cli): expose capture decoding reporting and trace export

Commit: `5a13ceea2d76`

**Intent and problem:** Make the reviewed offline analysis modules usable through the installed rtostwin command.

**What changed:** Add decode, report and perfetto commands accepting raw files or capture directories, optional identity-checked application ELF/tool path, bounded collection options, stdout or exclusive new output. Document exact limitations, identity rules, exit codes and Perfetto mapping.

**Design rationale and trade-offs:** All three commands share the same bounded decode path and publication helper so behavior does not diverge. Existing validate/doctor/build/inspect/capture commands keep their semantics. Semantic/read/output errors return1, argparse usage2 and interruption130. A successful parse with damaged evidence returns0 while retaining explicit diagnostics; users must not interpret that as a complete capture or hardware proof.

**Validation:** Analysis suite25passed after repartition; earlier combined analysis/state/wire/entrypoint54passed before the provenance addition, whose covering20passed. End-to-end commands decode real frozen bytes, render reports, create trace JSON, reject existing output, fail collection limits without a partial output and return an error for missing input. Native CTest49/49, legacy11/11, bridge79/79 and repository checks pass. Whole Python gate is recorded separately after integration.

**References:** A7-3; docs/guides/offline-analysis.md; frozen protocol/v2/fixtures/golden.json; primary GNU and Perfetto references cited in the guide; private analysis-review.md.

## 194. docs(analysis): record reviewed offline tooling and remaining gates

Commit: `380a6243cfb4`

**Intent and problem:** Make the committed analysis capability and its remaining diagnostic and hardware limits visible without calling A7-3 complete.

**What changed:** Update the progress table and checkpoint with the five focused analysis commits, full Python and required repository verification, matched-ELF review results and explicit open diagnostic/panic/generator work. Resolve the prior CLI commit reference in the ledger.

**Design rationale and trade-offs:** A parser/report command can be ready while the diagnostic and physical acceptance gate is still incomplete. The record distinguishes static/native software evidence from reset retention and MCU timing. Ruling: A7-3 remains partial until diagnostic case work is reviewed; no feature count is inflated by counting modules as completed plan tasks.

**Validation:** Full Python suite with ARM_NONE_EABI_GCC, FreeRTOS and actual pinned SEGGER source:456passed,1Windows directory-symlink privilege skip in244.51s. Legacy11/11; bridge79/79; host-debug configure/build and CTest49/49; repository394original paths/262immutable files/92active links passed. Graph refresh1633nodes3043edges269sourcefiles. A8 draft25focused tests are explicitly outside this combined checkpoint.

**References:** docs/reports/portable-sdk-progress.md; docs/guides/offline-analysis.md; private analysis-review.md round1/5 1addressed0open; original A7-3 acceptance and R-1 hardware gates.

## 195. feat(examples): reproduce contention and interrupt deadline models

Commit: `0e61f7d16462`

**Intent and problem:** Provide runnable before/after diagnostic software cases using actual SDK frames and an independent model result.

**What changed:** Add a strict native C producer modelling a resource held across slow work and an interrupt source consuming task execution time. A host runner builds one producer, emits four raw capture bundles, retains model truth separately on stderr, and creates reports/instant traces. The integration regression compares completion/deadline annotations and IRQ counts with model results and verifies output preservation and source identity inputs.

**Design rationale and trade-offs:** Deterministic logical time makes the protocol and analysis flow reproducible without presenting simulated scheduling as physical MCU evidence. Moving slow work outside the model resource reduces blocked ticks7900to200; reducing model IRQ frequency changes completion1000to280ticks. These are assigned model values, not measured CPU improvements or an actual priority-inheritance kernel. Ruling: the two software cases are useful independent work while hardware is absent, but A7-3 remains partial and the fault/watchdog/physical gates stay open. Recipe identity hashes declared project inputs and compiler driver, with unrecorded system-header/tool subprocess/environment limitations explicit.

**Validation:** Missing-runner RED then native build/round-trip GREEN. Independent review found omitted flight/health header dependencies; a fresh fixer added both families and an actual-hash regression (RED KeyError then1passed in2.10s). Scoped re-review: spec PASS and quality PASS, round1/5 1addressed0open. Parent ran the reviewed runner into a new directory and retained all four actual raw captures. Full earlier analysis checkpoint456passed1skip predates this recipe correction and is not represented as its final gate.

**References:** A7-3 diagnostic requirements; docs/protocol/v2.md; real SDK producer core and ordinary ISR API; private diagnostic-review.md and diagnostic-p2-fix.diff. Model scheduling assumptions are original and explicit; no claim of external algorithm or measured hardware performance.

## 196. docs(evidence): retain native diagnostic captures and assumptions

Commit: `160a98c52c8d`

**Intent and problem:** Keep the reviewed before/after raw software evidence and its interpretation available independently of ignored build output.

**What changed:** Retain four exact raw streams, model values, driver/source hashes and reproduction recipe under a dated evidence directory. Document event meanings, model calculations, proposed changes and physical acceptance procedures in the diagnostic guide.

**Design rationale and trade-offs:** Raw bytes and separately recorded model outcomes let a later reader check the explanation. The receipt explicitly identifies assigned logical time, partial toolchain identity and missing physical evidence; source-code annotations are not automatically inferred mutex ownership. No board, actual kernel scheduling improvement or reset recovery is claimed. Ruling: fault/watchdog remains an open third case rather than being filled with a fabricated panic body.

**Validation:** The reviewed native runner completed into build/diagnostic-cases-20261110-reviewed. An independent receipt check confirmed all four raw hashes, application identities, frame/record continuity and completion/deadline arguments against the saved model values: contention4records before/after, interrupt-storm21before/3after. Dedicated review and scoped recipe fix passed; historical original evidence was untouched.

**References:** examples/diagnostic_cases/README.md; evidence/portable-sdk/2026-11-10-native-diagnostics/receipt.json; A7-3 and R-1 physical acceptance; private diagnostic-review.md.

## 197. test(sdk): add panic schema validation primitives

Commit: `d1162221b804`

**Intent and problem:** Freeze the retained-body integrity boundary before adding a fault writer.

**What changed:** Add the private IEEE CRC32 and exact 256-byte schema validator, with independent CRC vectors, malformed-body checks and caller identity/fingerprint validation.

**Design rationale and trade-offs:** A committed byte pattern is usable evidence only when its shape, reserved fields, identity and checksum agree. Keeping validation independent from capture lets recovery reject interrupted or stale records without invoking the fault path. These initial primitives were experimental until later source selection and public API integration.

**Validation:** Initial CRC/validator targets passed2/2 after missing-implementation RED. Final reviewed series passes9focused retention targets and integrated host-debug58/58; no physical reset proof.

**References:** Frozen docs/protocol/v2.md PANIC schema1; private panic-report.md and panic-review.md; standard IEEE CRC32 vector.

## 198. feat(sdk): add retained panic slot publication primitive

Commit: `13faf216969e`

**Intent and problem:** Reject a fault record interrupted during replacement instead of exposing plausible partial evidence.

**What changed:** Add volatile retained slot operations that invalidate the old commit marker, write body/CRC with ordering and publish the aligned COMT word last. Add interruption injection around publication writes.

**Design rationale and trade-offs:** One slot cannot preserve both an old and a partially written new record. The chosen policy permits losing the old record but rejects uncertainty. CPU/compiler ordering is necessary; it does not prove cache persistence or RAM survival across a device reset. Single fault writer and no NMI reentry remain explicit preconditions.

**Validation:** Publication interruption tests cover marker/body/CRC boundaries in the final9-target focused suite; independent retention review found no publication blocker. Integrated native58/58 passed.

**References:** docs/protocol/v2.md commit/CRC rules; sdk/src/panic/panic_slot.c; docs/guides/panic-retention.md.

## 199. feat(sdk): add experimental bounded panic capture

Commit: `b3a47f7500b7`

**Intent and problem:** Capture supported scalar and stacked fault context without the normal recorder service path.

**What changed:** Add configure/capture/read/clear, trusted application firmware identity and RAM bounds, capability-gated frame access, validity bits and output-preserving recovery checks.

**Design rationale and trade-offs:** Fault code cannot rely on a functioning RTOS, ordinary locks, time provider, transport or allocator. The writer stores directly into retained memory rather than allocating a256-byte automatic buffer. Unsupported or unsafe fields remain unavailable, and failed reads leave the caller's bytes unchanged. This checkpoint became usable only with subsequent platform, build and history integration.

**Validation:** Basic/extended/bounds/stacking/lazy/context cases pass in the final focused suite; actual M0+/M4 compilation and later startup links pass. Review also produced a real C body accepted by the current host validator.

**References:** A7-2 public API and frozen PANIC validity layout; private panic-report.md; docs/guides/panic-retention.md.

## 200. build(sdk): reserve panic retention and emergency entry

Commit: `6a5c902d5919`

**Intent and problem:** Give retained evidence and exception entry explicit application-owned memory contracts.

**What changed:** Reserve aligned NOLOAD panic/history sections in both reference linker scripts and provide optional assembly preserving original MSP/PSP/EXC_RETURN before switching to an application emergency stack.

**Design rationale and trade-offs:** Ordinary BSS/data startup would erase evidence. Separate linker ranges make that boundary inspectable. The shim does not seize vectors or provision an emergency stack; applications must connect it and prove accessible stack/storage and reset-domain behavior. It cannot recover damage that prevents exception entry itself.

**Validation:** Final pinned CMSIS/startup/entry suite10/10 verifies actual M0+/M4 compilation, assembly/disassembly and linked NOLOAD placement against startup ranges. No physical reset or stack-high-water measurement is inferred.

**References:** examples/stm32f401re/firmware.ld; examples/ti_mspm0g3507/firmware.ld; pinned CMSIS/vendor startup references in dependencies.lock.json and panic-report.md.

## 201. feat(sdk): add experimental committed history store

Commit: `6461d117e780`

**Intent and problem:** Keep fault evidence independent of the ordinary consuming event ring.

**What changed:** Add separately allocated retained event slots with individual generation/CRC/commit and committed membership metadata. Add explicit rearm, validated read and interrupted-publication tests.

**Design rationale and trade-offs:** Normal ring indices and a partially published event are unsafe recovery authorities. Independent slot and membership commits let the reader reject ambiguous overwrite state. Separate allocation is counted explicitly rather than claiming that already consumed streaming history still exists. The initial fixed-size experiment was parameterized in the next checkpoint.

**Validation:** Membership corruption, interrupted overwrite and generation/sequence cases pass in the final9focused targets; independent review accepted the transaction model. Retained storage is separately reported, not folded into the minimal budget.

**References:** A7-2 optional retained history; sdk/src/panic/panic_history.c; private panic-review.md membership analysis.

## 202. feat(sdk): bound full retained history by configured capacity

Commit: `01d6bfd82bdb`

**Intent and problem:** Make full history capacity explicit and expose its separate storage cost.

**What changed:** Parameterize retained slots1..65535, default to configured recorder capacity, and return caller-owned history records with their acquisition epoch and record-schema identity. Update linker layout and bounds tests.

**Design rationale and trade-offs:** A fixed four-record experiment would not implement optional full retained history. The frozen PANIC body still holds at most four inline events, while full history is a separate allocation. The retained layout costs44+40*N bytes plus ordinary armed state; capacity is a real resource choice, not free buffering.

**Validation:** Capacity/full-read tests pass; actual linked startup fixtures check NOLOAD section placement and configured sizes. Full normal-context reads remain linear and must be serialized with recording. No enabled-feature numerical budget is certified.

**References:** Frozen PANIC inline limit versus A7-2 full-history requirement; public panic history record contract; docs/guides/panic-retention.md.

## 203. feat(sdk): validate inline panic history conservatively

Commit: `8ab2af88d42e`

**Intent and problem:** Include only independently proven records that the frozen PANIC body can represent.

**What changed:** Select at most the newest four committed members, require matching nonzero acquisition epoch and schema1-compatible event IDs, and leave last-attempt sequence unavailable.

**Design rationale and trade-offs:** A committed history member does not establish the last attempted recorder sequence. Schema2-only events cannot be relabeled as schema1, and records from another clock epoch cannot inherit the panic context. Selected members have independent integrity; a corrupt older unselected member invalidates full history but does not erase valid evidence from the selected newest members.

**Validation:** Epoch, schema-only ID and selected/nonselected corruption regressions pass in the focused9targets. Independent review accepted this bounded evidence policy without treating it as a complete timeline.

**References:** docs/protocol/v2.md PANIC event validity and history fields; private panic-review.md; sdk/src/panic/panic_history.c.

## 204. feat(sdk): integrate opt-in panic and retained history

Commit: `7608653ae0c0`

**Intent and problem:** Connect reviewed primitives to actual SDK source/profile selection and successful event publication.

**What changed:** Add default-off panic/history selectors and fingerprint terms, stateless feature-off APIs, CMake selection, successful-ring mirror integration and lifecycle disarming/rearm rules.

**Design rationale and trade-offs:** A parallel experimental source directory would not make a usable SDK feature. The real build must choose enabled implementation or zero-state stubs, reject incompatible profiles and distinguish ABI-affecting feature choices. Reading old history before explicit rearm preserves previous-boot evidence; new recording cannot silently overwrite it during ordinary initialization.

**Validation:** Integrated host-debug58/58 passes, including feature-off, ring mirror and capture/history tests. Controlled minimal fixture remains5358/4906flash and968static; disabled macro consumer0SDKbytes. These are compile/link measurements, not runtime budgets.

**References:** sdk/CMakeLists.txt; sdk/include/rtostwin/config.h; A5 profile boundaries; private panic-report.md.

## 205. build(cli): identify and inspect opt-in panic packages

Commit: `dafe5f0c4411`

**Intent and problem:** Make panic/history feature selection visible and verifiable in SDK packages.

**What changed:** Add strict CLI fields, matching C/Python fingerprints, CMake arguments, canonical generated-header V5, required public headers and enabled archive implementation checks while retaining frozen old contracts.

**Design rationale and trade-offs:** A feature flag without package identity or inspection can pair incompatible application headers and libraries. Zero feature terms preserve legacy/minimal identities; enabled terms include the separate history capacity. The initial symbol predicate was later strengthened by the focused inspection fix after review.

**Validation:** Actual M4 feature package and guard/fingerprint checks pass; legacy flight/worker inspection passed18/18 in the final correction. The preserved worker-v1 artifact47ad58167e77f4509b03a3824f6b7e14b270bd4c819104f0cef22126f7326338 remains accepted by the current installed CLI.

**References:** host/cli/src/rtostwin_cli/{config,build,manifest}.py; tests/cli/test_panic_config.py; canonical contract versions recorded in panic-report.md.

## 206. feat(sdk): add Cortex-M panic port and fault boundary checks

Commit: `0d9dfcdfcb54`

**Intent and problem:** Provide concrete capability-gated Cortex-M context binding and document integration obligations.

**What changed:** Add CMSIS M0/M4 port source, public adapter declaration, no-M4-register behavior on M0, gated fault address registers and conservative extended/lazy-frame handling. Add boundary checks and the retention guide.

**Design rationale and trade-offs:** A core family name is insufficient permission to read optional status or stacked floating-point state. The port deliberately declines uncertain context instead of forcing lazy state or fabricating zeros as valid evidence. Application-owned handlers, accessible memory and emergency-stack setup remain necessary.

**Validation:** Pinned real device/CMSIS sources compile and link for M0+/M4; final entry/startup suite10/10 and native58/58 pass. Individual compiler frames are reported separately from unmeasured complete stack high-water.

**References:** Pinned CMSIS5.9.0, ST2.6.10 and TI2.05.00.05 sources from dependencies.lock.json; sdk/ports/cortex_m/panic_core.c; docs/guides/panic-retention.md.

## 207. perf(sdk): bound retained history publication work

Commit: `9ab5bee5224c`

**Intent and problem:** Keep optional history mirroring from scanning capacity-sized storage while the recorder mask is held.

**What changed:** Validate committed metadata and one latest member during normal publication, calculate slot mapping in fixed32steps, and validate at most four members for fault inline recovery. Keep complete member validation in normal-context full read.

**Design rationale and trade-offs:** A capacity-sized masked scan could delay application interrupts as history grew. Independent member integrity and committed generation membership allow constant work for publication and bounded fault selection without trusting corrupt selected slots. Full-history recovery still rejects any corrupt member. This is an algorithmic bound, not proof of a two-microsecond mask duration.

**Validation:** Selected/nonselected corruption and complete-read distinctions pass in9focused targets; independent concurrency/transaction review approved the policy. Hardware latency, CPU and stack budgets remain open.

**References:** User nonblocking/RTOS interference requirement; private panic-review.md; sdk/src/panic/panic_history.c.

## 208. test(sdk): link panic retention with pinned startup code

Commit: `92ff176372bd`

**Intent and problem:** Check retention placement against real startup sources rather than only a synthetic linker script.

**What changed:** Extend Arm integration fixtures with pinned STM32/TI startup objects, real capture/history code, emergency entry, NOLOAD addresses/sizes and compiler frame records.

**Design rationale and trade-offs:** A section named noinit is not sufficient if the actual startup still clears or copies over it. Linked startup-range inspection establishes a narrower but useful static boundary. Synthetic application dispatch/SystemInit/main stubs remain explicit; the fixture cannot establish warm-reset RAM or cache behavior.

**Validation:** Pinned entry/startup suite10/10 passed. Recorded individual compiler .su frames include96bytecoreport/40bytecapture and bounded inline/member frames; no complete runtime stack claim.

**References:** tests/integration/test_panic_entry.py; dependencies.lock.json pinned startups; private panic-report.md compiler/link details.

## 209. fix(sdk): invalidate retained history after rejected mirror

Commit: `dd42d108b20d`

**Intent and problem:** Prevent a failed mirror from leaving apparently current old membership armed.

**What changed:** Invalidate membership and require explicit rearm when normal mirroring rejects an event, including sequence regression/wrap or exhausted generation state. Add the stale-state regression.

**Design rationale and trade-offs:** Keeping the previous membership armed after rejecting a new recorder event could misrepresent the retention lifetime. Explicit invalidation sacrifices uncertain history rather than hiding the discontinuity. Recovery exposes unavailable state instead of a plausible continuation.

**Validation:** The rejected-mirror regression and final focused9targets pass; integrated native58/58 passed. Actual C body compatibility was independently checked against current host validation.

**References:** sdk/src/recording/ring.c mirror boundary; sdk/src/panic/panic_history.c; private panic-review.md.

## 210. fix(cli): verify complete panic package implementation

Commit: `eb88158002ec`

**Intent and problem:** Reject an enabled package whose archive no longer contains its advertised public implementation.

**What changed:** Require defined global public configure/capture/read/clear plus selected CRC/validation/slot functions; history-enabled packages also require public history wrappers and implementation functions. Add real archive-member deletion and artifact-rehash tests.

**Design rationale and trade-offs:** The earlier internal slot symbol survived removal of panic.c, so inspection could pass a package that consumers could not link. Requiring the complete selected public/support surface is the appropriate packaging check. Symbol presence does not authenticate code or prove its behavior, and frozen feature-off inspection remains unchanged.

**Validation:** Review reproduced the defect with an actual M4 archive. RED3failures/5passes becameGREEN9/9 across five removed members and a panic-only package; existing flight/worker18/18passed. Scoped independent review round1/5:1addressed0open, specPASS/qualityPASS. All36donor paths byte-match rootHEADafter replay.

**References:** Private panic-review.md R1 and panic-fix1.diff; tests/cli/test_panic_config.py; host/cli/src/rtostwin_cli/manifest.py.

## 211. docs(panic): record reviewed retention integration and hardware gates

Commit: `e704a146857d`

**Intent and problem:** Make the integrated retained-fault feature and its limits traceable across all focused commits.

**What changed:** Backfill14detailed commit explanations with root references, intent, code changes, engineering tradeoffs, covering evidence and primary references. Update the progress table and integration checkpoint without closing hardware gates.

**Design rationale and trade-offs:** The public capture/read/clear API is useful normal application evidence retrieval, but no automatic transport exporter is promised. Ruling: this is the agreed A7-2 software boundary; normal-context export diagnostics belong to A7-3 and warm-reset/watchdog behavior remains R-1/A7 hardware evidence. During integration a Windows line-ending interruption skipped the packaging checkpoint; source comparison caught it, the exact four-file commit was restored, and all36reviewed donor paths now match without rewriting history or losing the saved hardware draft.

**Validation:** Root host-debug configure/build58/58CTest and repository394original/262immutable/95links passed. Reviewer independently checked actual C body against root host validation. Original review1P2 missing-public-API archive proof was fixed with9actual package/member regressions,18legacy feature checks and scopedPASS/PASS round1/5 1addressed0open. Actual isolated user-wheel import loads both profiles and still inspects preserved worker-v1 artifact47ad58167e77f4509b03a3824f6b7e14b270bd4c819104f0cef22126f7326338. No mixed-revision full suite is represented as the final root gate.

**References:** docs/guides/panic-retention.md; docs/reports/portable-sdk-progress.md; private panic-report.md,panic-review.md,panic-fix1.diff; frozen docs/protocol/v2.md; pinned CMSIS/vendor sources recorded in dependencies.lock.json.

## 212. feat(hardware): add cited narrow reference device profiles

Commit: `a216e4834f90`

**Intent and problem:** Give hardware validation device-specific facts instead of inferring peripherals from a Cortex-M core name.

**What changed:** Add version1 STM32F401RE/LQFP64 and MSPM0G3507/LQFP64 catalogs with cited document revisions/sections, pinned header hashes, licenses and explicit coverage. Describe one F401 USART2/PA2/AF7/DMA1S6C4 route and DWT; TI exposes TIMG12 with no guessed physical TX or DWT.

**Design rationale and trade-offs:** A narrow reviewed subset is more defensible than an invented universal pin/DMA database. Clock rates and initialized state remain application assertions, and alternate silicon routes can be valid while outside this backend. Factual constraints are independently transcribed; vendor runtime source is not copied into these host catalogs.

**Validation:** Hardware integration covering set125passed, including actual M4/M0+ extended and legacy package comparisons. Source headers match recorded SHA256 values; official ST DS10086Rev5/RM0368Rev6 and TI RevC timer facts were checked. Independent review and scoped fix review pass; no physical board operation is certified.

**References:** Profile provenance URLs and pinned dependencies.lock.json revisions; docs/guides/hardware-schema.md; private hardware-review.md.

## 213. docs(schema): define the reviewed device profile format

Commit: `b2d2a287fbb2`

**Intent and problem:** Make profile structure and provenance inspectable by host tools and editors.

**What changed:** Describe versioned identity, device/package/CPU, narrow clock and UART/DMA capability tables, coverage text and mandatory provenance in a JSON Schema2020-12 document.

**Design rationale and trade-offs:** Profiles should not grow arbitrary untyped fields that can be mistaken for validated silicon support. This structural editor schema complements the dependency-free runtime checks; neither establishes live peripheral state. Catalogs remain host data and do not enter target firmware.

**Validation:** JSON was generated and parsed successfully; profile loading/negative field tests are in the125passing configuration/inspection set. Runtime constraint checks remain authoritative. No JSON-schema validation library was added as a runtime dependency.

**References:** hardware/profiles/*/profile.json; A8-1 versioned profile requirement; https://json-schema.org/draft/2020-12/schema .

## 214. docs(schema): describe versioned project hardware selections

Commit: `78110f5f7a5d`

**Intent and problem:** Provide an explicit editor contract for the optional target/recorder/hardware extension.

**What changed:** Describe complete three-table presence, backend-specific namespaces, callback/resource shapes and default application ownership while retaining existing project/build/sdk/rtos fields, including the now-integrated panic selectors.

**Design rationale and trade-offs:** Separate hardware and recorder assertions prevent a selected pin from silently changing the portable archive ABI. Structural schema acceptance is not semantic route, ownership or hardware proof; runtime validation checks those boundaries separately. The review's initial donor-only SDK-field mismatch was resolved by integrating the actual runtime contract and adding alignment regression.

**Validation:** Schema is valid JSON; the125passing focused set includes all three panic selectors with hardware, unknown fields/types, stale namespaces and normalized manifest reconstruction. Re-review reports3findings addressed,0open. No generator or hardware initialization is claimed by this schema.

**References:** A8-1/PRD A8; docs/guides/hardware-schema.md; private hardware-review.md and hardware-fix.diff.

## 215. feat(hardware): resolve typed selections and validation coverage

Commit: `f195244606b1`

**Intent and problem:** Resolve exact device/backend selections with strict types and honest static/asserted/unavailable coverage.

**What changed:** Add versioned parsing, unknown-key/type/identifier/namespace checks, cited catalog loading, counter/guard arithmetic, narrow pin/DMA/priority checks and application-only custom targets. Package host catalogs in wheels and locate them from source, venv or the imported user-site installation.

**Design rationale and trade-offs:** Core ISA support cannot identify vendor resources. Known constraints reject contradictions; custom labels preserve useful project information without guessed registers or pins. Guard intervals must be shorter than a32-bit counter wrap, and divider arithmetic cannot silently truncate frequency. Catalog lookup follows the imported package's installation origin so a user installation does not select unrelated global data.

**Validation:** Focused covering set125passed. Actual separate venv wheel loaded both profiles; after review correction, an actual wheel installed with --user under isolated PYTHONUSERBASE also loaded both outside the checkout. Its imports did not load serial/numpy/scipy/matplotlib, and preserved worker-v1 inspection passed unchanged. User-site regression also exercises a separate interpreter/install-layout fixture.

**References:** A8-1; profile provenance; private hardware-review.md (user-site finding) and hardware-fix.diff; docs/guides/hardware-schema.md.

## 216. feat(hardware): validate declared resource ownership and grants

Commit: `2a6514c94116`

**Intent and problem:** Reject declared conflicts before generated code can appear to own application peripherals.

**What changed:** Derive exclusive claims only from reviewed backends, validate reservation shape/duplicates/owners, reject shared use of dedicated UART/DMA resources and require every selected resource in an owned-mode grant. Report undeclared-use and live-state checks as unavailable.

**Design rationale and trade-offs:** A string naming an arbiter does not implement a safe shared driver. Dedicated backends therefore reject conflicting ownership; applications may instead bind an existing connection through the uplink contract. Grants are explicit permission for later reviewed templates, not evidence that initialization has run. System-clock/SysTick/vector grants are outside the model.

**Validation:** Conflict, duplicate/malformed reservation, shared UART and missing/extra grant regressions pass within the125test covering set. Independent task review and scoped correction pass. No resource discovery or hardware takeover is performed.

**References:** A8 ownership requirements; sdk/include/rtostwin/uplink.h and dedicated UART guide; private hardware-review.md.

## 217. feat(cli): validate canonical hardware configuration in packages

Commit: `8f600d8bdc81`

**Intent and problem:** Carry hardware definitions through project loading, validation and package inspection without changing legacy ABI identities.

**What changed:** Add three optional complete sections to ProjectConfig, normalize application defaults without mutating input, expose coverage in validation JSON and reconstruct strict canonical hardware metadata during inspection. Preserve panic/history selectors during integration. Reject non-mapping manifest sections as ManifestError.

**Design rationale and trade-offs:** Full configuration identity must distinguish hardware choices even when the reusable portable archive bytes match. Existing configurations keep their exact normalized shape and fingerprint. Inspection uses typed reconstruction and canonical equality instead of accepting extra arbitrary metadata. A malformed package should produce a controlled rejection, not an uncaught traceback.

**Validation:** RED malformed manifests and user lookup cases becameGREEN125focused tests after a fresh fixer. Actual M4/M0+ extended-vs-legacy packages have matching archive SHA256/corefingerprint and different artifact identities; both inspect. Rehashed malformed/canonical metadata and legacy/off package contracts are covered. Scoped review round1/5:3addressed0open, specPASS/qualityPASS. Root native58/58 passed after integration.

**References:** A8-1; frozen canonical header contracts V1-V5; tests/cli/test_hardware_config.py; private hardware-review.md and hardware-fix.diff.

## 218. docs(hardware): explain schema coverage and verified installation paths

Commit: `25d3d7a942c7`

**Intent and problem:** Document the implemented configuration boundary and the remaining generation and hardware work.

**What changed:** Add a complete hardware TOML example, clock/guard units and wrap limits, narrow reference/custom coverage, declared resource/ownership semantics and source provenance. Split progress into A8-1/A8-2/A8-3 and record the reviewed software checkpoint.

**Design rationale and trade-offs:** A configuration can be statically consistent while the peripheral is uninitialized or the board wiring is wrong. The guide therefore separates proven static facts, application assertions and unavailable readback/timing. Ruling: A8-1 is a completed local software gate; binding generation and opt-in initialization are not implied by a successful validation report.

**Validation:** Fresh fixer covering set125passed; scoped review round1/5 3addressed0open specPASS/qualityPASS. Actual wheel dc68579779f8ce98e74e9a6d507aec593fd50d0c4e107876b6c80349cc85b397 installed with --user under task-specific PYTHONUSERBASE, loaded both profiles outside the checkout and inspected preserved worker-v1 artifact47ad58167e77f4509b03a3824f6b7e14b270bd4c819104f0cef22126f7326338. Separate venv wheel lookup passed; no serial/numpy/scipy/matplotlib imports. Root native58/58 and repository preservation checks passed after panic integration.

**References:** docs/guides/hardware-schema.md; machine-readable hardware/profile provenance; private hardware-review.md,hardware-fix.diff; A8-1 and later A8-2/A8-3 acceptance.

## 219. feat(examples): recover and export modeled fault evidence

Commit: `04e231f3aff7`

**Intent and problem:** Exercise actual retained panic APIs through the existing host decoder while keeping modeled entry and physical reset clearly separate.

**What changed:** Add a native C model using the real capture/read/history implementation, ordinary-port-call guards during capture, identity mismatch/output preservation, normal rebinding, explicit clear and application-owned three-chunk PANIC export through production C wire helpers. Add a runner retaining source/driver recipe, raw bytes, model results and report; test final-chunk loss rejects partial panic.

**Design rationale and trade-offs:** Hand-authored panic fixture bytes alone cannot verify interoperability with the actual fault writer. This model captures and reads a real committed body before serialization, while modeled PC/LR, unknown fault time and same-process rebinding remain explicit. It neither raises an exception nor proves watchdog/startup/cache/RAM retention. The normal example uses repository-private encoding helpers and does not introduce an installed automatic transport API or transport calls in fault context.

**Validation:** Missing-runner RED then focused integration GREEN1passed in3.60s. An actual reviewed runner invocation produced a validated six-frame stream with one256-byte panic, one inline history event and preserved reason42/PC0x08001235/LR0x08001001. Mismatched read leaves output unchanged; dropping the final PANIC chunk exposes no panic. Independent example review: specificationPASS and qualityPASS, no findings. Combined root Python verification is recorded separately after completion.

**References:** A7-3 normal-context diagnostic flow; reviewed A7-2 public panic API; docs/protocol/v2.md; examples/diagnostic_cases/README.md; private fault-diagnostic-review.md.

## 220. docs(evidence): retain fault model bytes and combined software checkpoint

Commit: `e660a70`

**Intent and problem:** Preserve actual native C recovery/export bytes and distinguish the completed software checks from missing physical evidence.

**What changed:** Add the582-byte six-frame raw stream, its validated256-byte recovered body and a dated source/driver/model receipt. Update diagnostic reproduction links and task progress with the reviewed three native flows, integrated panic and hardware validation, and current generation review state.

**Design rationale and trade-offs:** Keeping both raw stream and recovered body supports later parser and CRC inspection. Native stack addresses may vary, so the receipt hashes the observed bytes rather than promising deterministic addresses. No exception/watchdog/reset occurred and no MCU ELF is claimed. Physical diagnostic acceptance stays open despite useful actual-code interoperability. Ruling: the full521-test checkpoint excludes the unintegrated generator branch and is not advertised as whole-product completion.

**Validation:** Combined root suite521passed/1Windows symlink-privilege skip in261.79s with actual SEGGER dependency. Separate legacy11/11 and bridge79/79 passed; host-debug58/58 and preservation checks passed. Receipt verified stream hash and one complete panic withPC0x08001235; dropping its final chunk is rejected by the focused integration test. Graph1798nodes3399edges301files. Independent fault example review specPASS/qualityPASS.

**References:** evidence/portable-sdk/2026-11-10-native-fault/receipt.json; examples/diagnostic_cases/README.md; docs/reports/portable-sdk-progress.md; private fault-diagnostic-review.md; frozen docs/protocol/v2.md.

## 221. feat(cli): add guided project configuration

Commit: `8e55ddd`

**Intent and problem:** Give users a guided route to a valid project configuration without requiring them to hand-edit every backend field or guess which profile capabilities apply.

**What changed:** Add interactive and JSON-answer configuration, strict answer validation, fresh transport-specific backend sections, TOML output, explicit replace behavior and a `configure` CLI command. Update the CLI guide and add focused configuration tests.

**Design rationale and trade-offs:** Configuration reuses the existing parser and hardware/resource validators, so interactive and scripted answers share one contract. New output is protected by default and existing input is preserved. The command selects configuration; it does not scan application source, locate instrumentation points or insert `record`/`poll` calls. The application remains responsible for placing those calls.

**Validation:** `tests/cli/test_configure.py` is included in the integrated Python suite (563 passed, 9 skipped on 2026-11-12). Tests cover transport changes without stale fields, invalid answers before writes, duplicate JSON keys, interactive configuration and explicit replacement.

**References:** `host/cli/src/rtostwin_cli/configure.py`; `tests/cli/test_configure.py`; `docs/guides/cli.md`; A8-3 in `docs/superpowers/plans/2026-11-08-portable-sdk-implementation.md`.

## 222. feat(sdk): generate reviewed owned initializers

Commit: `2dad4ee`

**Intent and problem:** Generate optional device initialization only when the selected device/backend is reviewed and the project explicitly grants every claimed peripheral resource.

**What changed:** Add reviewed STM32F4 and TI MSPM0 owned-init templates and integrate them with deterministic generation. Emit only the selected reviewed initializer, validate exact resource grants and compile the generated source against the pinned vendor device headers.

**Design rationale and trade-offs:** Application bindings remain the default. Generated initializers do not silently take over clocks, vectors or unrelated callbacks. Narrow templates are easier to review against device headers than a generic generator that guesses register setup from a Cortex-M core name. A successful compile does not show that the board has those resources free or that the initialization works electrically.

**Validation:** The integrated Python suite passed 563 tests with 9 skips on 2026-11-12. Owned-generation tests cover exact templates, insufficient/extra grants, unsupported custom targets and compilation against the pinned STM32/TI headers. Hardware execution of generated initialization remains open.

**References:** `hardware/templates/owned/`; `tests/cli/test_owned_generation.py`; `docs/guides/generated-bindings.md`; reviewed profile provenance under `hardware/profiles/`.

## 223. feat(sdk): add F401 SPI2 interrupt controller

Commit: `16c498f`

**Intent and problem:** Supply one concrete SPI controller binding for the existing bounded SPI controller while keeping the STM32F401 UART/DMA path as the example default.

**What changed:** Add an STM32F401xE-only SPI2 IRQ driver and public binding header, a host register fake and driver tests. Add opt-in `RTOSTWIN_REFERENCE_TRANSPORT=SPI` example wiring. The binding uses PB12 CS, PB13 SCK, PB15 MOSI, PB14 MISO, mode 0/MSB-first, the `/256` divider, and PC0/PC1/PC2 READY/DONE/ACCEPT inputs. It uses bounded byte interrupts and the existing application service loop; it does not use DMA or create another RTOS task.

**Design rationale and trade-offs:** Keeping the UART default avoids changing existing example behavior. The controller owns its segment pointers until SPI is no longer busy, TX is empty and RX is drained; cancellation and peripheral errors complete only after that quiescence check. Pull-downs give disconnected handshake inputs a safe low state. This driver owns the listed SPI/GPIO resources and is specific to the reviewed F401 register map.

**Validation:** The native register-fake test covers initialization and pull configuration, byte segment progression, success, cancellation and overrun failure. `ctest --preset host-debug -R spi --no-tests=error` passed 5/5; the complete host CTest passed 59/59. Fresh UART and SPI F401 images linked at text/data/BSS 15,600/16/5,048 and 18,364/16/5,176 bytes. No board capture or measured SCK was produced.

**References:** `sdk/ports/stm32f4/spi_irq.c`; `tests/unit/test_transport_stm32f4_spi.c`; `docs/protocol/spi-link.md`; ST [RM0368 Rev 6](https://www.st.com/resource/en/reference_manual/dm00096844-stm32f401xb-c-and-stm32f401xd-e-advanced-arm-based-32-bit-mcus-stmicroelectronics.pdf), [STM32F401RE datasheet](https://www.st.com/resource/en/datasheet/stm32f401re.pdf), and pinned `cmsis-device-f4` 2.6.10 header.

## 224. feat(examples): add MSPM0G3507 SPI capture peer

Commit: `0f19073`

**Intent and problem:** Provide the other half of the SPI reference link: firmware that receives, checks and exports actual SDK frames while demonstrating a bounded peer that can run without an RTOS.

**What changed:** Add a bare-metal MSPM0G3507 LaunchPad build using pinned TI driverlib/startup sources, SPI1 mode-0 receive, separate GPIO CS-edge monitoring, READY/DONE/ACCEPT, bounded FIFO IRQ quotas and binary UART0 export through the XDS virtual COM port. The peer has two static frame slots; a separate test build holds both slots to exercise READY backpressure. Add a receiver invalidation call for peripheral receive errors and a regression test.

**Design rationale and trade-offs:** The peer loop services pending close/export work and then uses `WFI`; it does not start a task, allocate memory or take over SysTick. A separate GPIO observes CS edges; the SPI idle interrupt is only a wake hint, and the implementation leaves CSCLR disabled. Slot ownership ends when bytes have been copied into the UART FIFO, which does not prove the host received or persisted them. The code is one MSPM0 board example, not a portable SDK target-mode API.

**Validation:** The normal peer cross-build linked at text/data/BSS 6,776/0/2,376 bytes; the full-peer test image linked at 6,460/0/2,376. The full Python, bridge, legacy C, host CTest and repository checks passed on 2026-11-12. No two-board capture, logic trace or physical recovery test has run.

**References:** `examples/spi_receiver/receiver.c`; `examples/spi_receiver/ti_mspm0g3507/`; `tests/hardware/spi_capture/README.md`; TI [MSPM0G350x Errata Rev H](https://www.ti.com/lit/er/slaz742h/slaz742h.pdf) and [LP-MSPM0G3507 User's Guide Rev E](https://www.ti.com/lit/ug/slau873e/slau873e.pdf); pinned MSPM0 SDK 2.05.00.05 and CMSIS 5.9.0.

## 225. docs(spi): record board reference and hardware gate

Commit: `8ddacd5`

**Intent and problem:** Make the implementation status reviewable without turning successful cross-builds into an unsupported hardware claim.

**What changed:** Document F401 SPI selection and MSPM0 wiring/build steps, the calculated (unmeasured) SCK rate, the two-image full-peer procedure, the physical test checklist and the explicitly open board gate. Update the implementation checklist and progress table for A6-3/A8-2/A8-3, and record the current integrated software verification results.

**Design rationale and trade-offs:** The protocol contract and reference pin map are separated from physical acceptance. The checklist calls for raw byte captures, peer/controller counters and analyzer traces before the hardware gate can pass. Software configuration/generation does not replace manual instrumentation placement in user source. The report also states that a reviewed M0+/M4 profile does not prove support for every MCU in those core families.

**Validation:** After the documentation changes, `tools/check_repository.py` passed and `git diff --check` was clean. At the checkpoint, Python passed 563 tests with 9 skips, bridge pytest 79/79, legacy C 11/11, host CTest 59/59, focused SPI CTest 5/5, and all four F401/MSPM0 cross-builds linked. No hardware run is claimed.

**References:** `docs/protocol/spi-link.md`; `docs/guides/spi-controller.md`; `examples/spi_receiver/ti_mspm0g3507/README.md`; `tests/hardware/spi_capture/README.md`; official ST/TI documents listed above.

## 226. build: prepare clean release configuration

Commit: `7c3937b` on the separate clean `main` history.

**Intent and changes:** Establish the build files, dependency lock and a minimal ignore file for the publication tree. Root CMake builds the SDK without depending on the development-only test tree.

**Rationale and validation:** The local development branch keeps its complete tests and CI. The release history has its own root so excluded development documents are absent from every reachable release commit. A fresh export configured and built the native SDK. Hardware proof remains separate.

**References:** `docs/reports/repository-publication-cleanup-2026-11-13.md`; release `CMakeLists.txt` and `cmake/`.

## 227. feat(sdk): include portable runtime and protocol

Commit: `2b5f9ba` on the clean `main` history.

**Intent and changes:** Add the SDK and protocol files from the tested development tree to the release, including compatibility code and reference ports.

**Rationale and validation:** Product files are kept together without carrying local historical evidence and test sources into the public history. Compared with development, release files matched byte-for-byte or differed only in line endings, excluding the deliberate root build/ignore changes. The fresh export built the SDK.

**References:** release `sdk/`, `protocol/`; local cleanup report.

## 228. feat(cli): include host tools and hardware profiles

Commit: `608ca98` on the clean `main` history.

**Intent and changes:** Add the host CLI, bridge, hardware profiles and generator templates needed to configure and use the SDK.

**Rationale and validation:** The release cannot omit the profiles and templates merely because they are data files; the CLI needs them. Its minimal configuration validated, and the CLI wheel installed in an isolated environment and loaded both profiles.

**References:** release `host/`, `hardware/`, `pyproject.toml`; local cleanup report.

## 229. feat(examples): include reference firmware

Commit: `81f21d8` on the clean `main` history.

**Intent and changes:** Add the reference application, F401 firmware, MSPM0 firmware and SPI capture peer without copying their local documentation and test directories into the release.

**Rationale and validation:** Keeping real firmware makes the release usable as a build reference. The prepared release candidate cross-built the F401 SPI image and MSPM0 peer with pinned dependencies. It was not exercised on physical boards.

**References:** release `examples/`; local cleanup report and `tests/hardware/spi_capture/README.md` on the development branch.

## 230. docs: record local publication cleanup

Commit: `2076a35` on `feat/portable-sdk`.

**Intent and changes:** Retain a local record of the worktree audit, byte-checked preservation archives, release history, verification and remote state.

**Rationale and validation:** Twenty-two old worktrees were removed only after 12,645 changed, untracked or ignored files were archived and verified. Their branches remain. Local `main` points at the clean release; the previous main and complete development branch remain available. Development legacy C passed 11/11, bridge tests 79/79, host CTest 59/59 and repository checks passed. GitHub was queried read-only and remains unchanged; existing remote history still contains docs and tests. No project license was invented.

**References:** `docs/reports/repository-publication-cleanup-2026-11-13.md`; `.cleanup-preservation-2026-11-13/`; `build/cleanup-audit-2026-11-13/`.

## 231. fix(examples): place boot vectors before build identifiers

Commit: `072ec70`

**Intent and changes:** Place the GNU build-ID note after the boot vector in both reference linker scripts. Physical F401 debugging found a reset PC of `0x14` because the note occupied the flash origin.

**Rationale and validation:** A successful ELF link cannot prove the processor will find its reset vector. The regression links real Arm fixtures with `--build-id=sha1` and verifies each board's vector address and retained build ID; both failed before the fix and pass after. The F401 booted after reflashing. The MSPM0 fix is link-verified only.

**References:** `tests/integration/test_reference_vectors.py`; `docs/reports/f401-hardware-session-2026-11-13.md`.

## 232. fix(stm32): wait for voltage scaling after PLL enable

Commit: `835d8e6`

**Intent and changes:** Move the F401 voltage-ready wait after enabling and locking PLL, before switching the system clock. On the board, the prior order stopped `board_init` while PLL was off and VOSRDY was low.

**Rationale and validation:** ST's RM0368 says the selected scale is applied when PLL is active. A source-order regression failed before the correction and passes after; the corrected board proceeds into the application. The clock is still not independently measured.

**References:** `tests/integration/test_f401_clock_sequence.py`; ST RM0368; hardware session report.

## 233. fix(clock): enable trace before reading DWT capability

Commit: `857070e`

**Intent and changes:** Enable trace access before testing the DWT cycle-counter capability, rather than relying on debugger state to make DWT registers readable.

**Rationale and validation:** An unsupported-capability regression now checks trace access was enabled before returning; it failed before the change and passes afterward. A subsequent board startup ran without requiring the previous debugger session. Device-specific unlock and unsupported counters remain separate port responsibilities.

**References:** `sdk/ports/cortex_m/clock_dwt.c`; `tests/unit/test_dwt_port.c`; hardware session report.

## 234. fix(cli): avoid redundant serial timeout resets

Commit: `0edb037`

**Intent and changes:** Only change the pySerial timeout when the requested value changes. Repeatedly writing the same timeout caused missing bytes on the tested Windows/ST-Link serial path.

**Rationale and validation:** Direct pySerial captured 468,673 consecutive bytes with no counter discontinuity; repeating a timeout assignment produced 220 discontinuities in 462,414 bytes. A regression failed before the fix and passes after. The fixed CLI captured both FreeRTOS and bare-metal SDK events with no observed diagnostics in 15-second runs. Two raw counter discontinuities near the end of another capture leave timeout changes at the deadline open for follow-up.

**References:** `host/cli/src/rtostwin_cli/capture_sources.py`; `tests/integration/test_capture_sources.py`; hardware session report.

## 235. fix(cli): preserve serial bytes near capture deadlines

Commit: `25f1eaf`

**Intent and changes:** Avoid changing an open serial port's timeout at the end of a capture. For a shorter remaining deadline, poll the already-buffered byte count and read no more than that count, sleeping briefly while idle.

**Rationale and validation:** The earlier fix stopped redundant timeout changes, but a raw counter run still showed two jumps near the deadline. A new regression demonstrated the port reconfiguration and passes after the fix. The repeated F401/ST-Link byte-counter capture delivered 466,530 consecutive bytes with zero discontinuities. A subsequent 60-second FreeRTOS capture decoded 60,734 events with no observed diagnostics or sequence gaps. One earlier run immediately after a firmware/baud change began with stale bytes; this is not claimed solved.

**References:** `tests/integration/test_capture_sources.py`; `docs/reports/f401-hardware-session-2026-11-13.md`; preserved raw captures.

## 236. docs: record F401 hardware results and fixes

Commit: `017fcab`

**Intent and changes:** Record the F401 debug findings, first captures, paired bare-metal and FreeRTOS measurements, local evidence archive and limits, and add the first hardware fixes to this ledger.

**Rationale and validation:** Hardware boot and clean short captures are distinct from whole-product certification. The report includes actual failing captures as well as the corrected results, complete linked-image sizes and the measurement boundaries; it leaves independent timing, stack, SPI and other hardware gates open.

**References:** `docs/reports/f401-hardware-session-2026-11-13.md`; locally preserved hardware session files.

## 237. docs: update F401 capture and optimized measurements

Commit: `9ee6dcd`

**Intent and changes:** Extend the local report and progress record with optimized paired image measurements, the deadline serial fix and repeated byte-counter and 60-second captures.

**Rationale and validation:** The optimized and unoptimized numbers must not be mixed. The measured record/poll section is not total SDK CPU; a repeated capture with no observed loss does not replace an independent event counter. The supplementary evidence ZIP is CRC-checked and locally retained.

**References:** hardware session report; `25f1eaf`; local evidence archives.

## 238. docs(stm32): update reference board capture status

Commit: `b5ad1f6`

**Intent and changes:** Update the F401 example guide to point to actual UART board execution and its hardware report.

**Rationale and validation:** The old statement that all physical UART capture was pending became stale after this session. It still explicitly leaves DMA error/cancel, timing and broader hardware validation open.

**References:** `examples/stm32f401re/README.md`; hardware session report.

## 239. perf(protocol): fold CRC bytes without a lookup table

Commit: `c8d035f`

**Intent and changes:** Replace eight per-bit CCITT steps with an algebraic byte update in the shared SDK frame CRC, using no static lookup table.

**Rationale and validation:** Polling/frame preparation dominated the measured workload. All 65,536 two-byte messages and every length from zero to 257 were compared against an independent bitwise reference, alongside existing golden frames. At the same 460800-baud 5 ms workload, the measured section sum dropped substantially. Faster results at a lower event rate are not acceptance of the 1 kHz CPU goal. No compiler optimization settings were changed between paired measurements.

**References:** `tests/unit/test_v2_protocol.c`; `docs/reports/f401-sdk-optimization-2026-11-13.md`; saved raw counter JSON.

## 240. perf(protocol): encode integers with fixed-width shifts

Commit: `9e91670`

**Intent and changes:** Use four fixed byte stores for 32-bit fields and two fixed halves for 64-bit fields instead of variable shifts in loops.

**Rationale and validation:** The Cortex-M4 disassembly showed a loop with variable 64-bit shifts for each timestamp. The portable stores preserve byte order without alignment or native structure-layout assumptions. Existing frozen protocol and full software regressions passed. Together with CRC folding, the paired images saved 24 flash bytes without additional static RAM; the 1 kHz CPU goal remains unmet.

**References:** `sdk/src/protocol/v2_encoder.c`; protocol golden fixtures; optimization report.

## 241. perf(core): shrink private transmit slot indices

Commit: `5c44a2c`

**Intent and changes:** Store the two-slot transmit queue's owned/building indices as signed bytes and its next index as a byte. The -1 sentinel and all payload capacities remain unchanged.

**Rationale and validation:** There are only two slots, so full-width indices waste storage. The new actual-Arm storage test failed with the old indices and passes with the change. Native 59/59 suites exercise ownership, lifecycle, failure/retry and immutable buffers. Linked paired images save 12 static RAM bytes at a small flash cost. Hardware 1 kHz runs still show zero rejected record calls but roughly 3% measured section accounting; this is not claimed as a CPU improvement.

**References:** `tests/integration/test_transfer_storage.py`; optimization report; `profile-results-smallindices.json` in the local hardware session.

## 242. test(clock): cover repeated guards and counter exhaustion

Commit: `a27eaba`

**Intent and changes:** Add clock tests for multiple raw-counter samples in the same guard interval, rejection of the unknown-time sentinel and arithmetic overflow.

**Rationale and validation:** A shared-clock arithmetic experiment was evaluated against these edge cases and measured on the board. Its small cycle difference and eight-byte flash growth did not justify keeping it; production clock code was restored. The edge-case tests pass on the retained implementation.

**References:** `tests/unit/test_clock.c`; optimization report; saved `clockfast` measurements describing the rejected experiment.

## 243. fix(uart): retain DMA transfers through direct-mode underruns

Commit: `ee6426b`

**Intent and changes:** Prevent the F401 UART backend from aborting a valid direct-mode DMA transmission when memory prefetch temporarily lags a peripheral request. Keep FIFO-underrun interrupt delivery disabled and acknowledge sampled FEIF without failing the frame. Genuine TEIF/DMEIF and explicit cancellation keep their failure/quiescence behavior.

**Engineering rationale and trade-offs:** The normal optimized reference exposed repeated partial `aa56` prefixes, envelope errors and device LOSS reports. Reverting the small indices did not remove them. Instrumentation hid the timing-sensitive failure, so a hardware breakpoint on the uninstrumented failure branch captured FEIF6 with 76 bytes remaining. ST explicitly documents retained requests without data loss for this case. The driver fixes direct mode, byte widths and single transfers, excluding FIFO/burst mismatch. This is a specific TX rule, not permission to ignore FIFO errors in arbitrary backends. No RAM, DMA buffer or workload reduction was used to hide it.

**Validation:** The transient-FEIF ownership regression failed before the change and passed afterward, including FEIF concurrent with completion and existing real-error/cancel tests. A 30-second repeat decoded 30,338 events with zero diagnostics, gaps or device LOSS. Other captures retained early CRC/boundary diagnostics; those are explicitly reported rather than discarded. Full raw evidence and the debugger log remain local.

**References:** [ST RM0368 rev 6, section 9.3.18](https://www.st.com/resource/en/reference_manual/DM00096844-.pdf); `tests/unit/test_transport_uart_dma.c`; `docs/reports/f401-sdk-optimization-2026-11-13.md`; local `dma-failure-gdb.txt` and preserved captures. No external source code was copied.

## 244. perf(protocol): retain only loss change counters

Commit: `67b6e4e`

**Intent and changes:** Replace the cached full LOSS wire snapshot with the four cumulative counters actually compared for replay change detection. Current sequence and flags remain in the frame workspace and wire output.

**Engineering rationale and trade-offs:** The cached sequence/flags were written but never read. Removing those fields saves eight linked static RAM bytes while preserving recording capacity, source-buffer lifetime and LOSS semantics. The linked flash cost is four bytes in the measured pair. This keeps the working buffers intact; it does not promise a large footprint reduction.

**Validation:** The actual Arm symbol-size test failed at 24 bytes before the change, then passed at 16. All 59 native suites passed at that checkpoint. Subsequent matched linked-image measurements show a total 20-byte RAM reduction with the preceding queue-index change. The overload fixture's 94 rejected calls matched the cumulative 94-drop LOSS snapshot, and recording recovered.

**References:** `sdk/src/protocol/metadata.c` reads/writes of `s_loss_previous`; `tests/integration/test_transfer_storage.py`; existing metadata/loss regressions; optimization report and local matched image maps.

## 245. perf(protocol): skip copies for in-place frame payloads

Commit: `38a0322`

**Intent and changes:** Skip payload movement when framing the already-built payload at `out+24`. Preserve `memmove` for every other input location, including overlaps in either direction.

**Engineering rationale and trade-offs:** Disassembly of the pinned nano C library showed that equal source/destination pointers still caused a byte-copy loop. The SDK already builds payloads in their final DMA slot, so that loop had no useful effect. A pointer equality check removes this work without an additional buffer, architecture dependency or compiler optimization attribute. The measured profiling images grow four flash bytes and consume unchanged static RAM.

**Validation:** A measured-copy fixture failed on the old implementation, then passed for all lengths 1–64, unaligned output, byte-identical frames, canaries and both overlap directions. All 60 native tests passed. At the same nominal 1 ms / 921600-baud workload, section accounting fell from 3.249% to 3.016% on FreeRTOS and 3.000% to 2.767% on bare metal; the under-1% target remains unmet. The final normal reference decoded 60,718 events in 60 seconds with no CRC/envelope errors, sequence gaps or device LOSS, plus a final partial-frame diagnostic from the timed capture.

**References:** actual `memmove` disassembly from Arm GNU 13.3.1; `tests/unit/test_v2_in_place.c`; frozen wire fixtures; local `profile-results-final-dma-cache.json`, `profile-results-inplace.json` and `inplace-reference-60s` evidence; optimization report. This optimization follows the existing payload placement in current SDK source.

## 246. docs: record SDK optimization measurements and open gates

Commit lookup: `git log --oneline --grep="docs: record SDK optimization measurements and open gates"`.

**Intent and changes:** Record the source-level optimizations, paired memory/stack measurements, masked-interval probe, actual DMA failure investigation, successful and failed captures, overload recovery and remaining acceptance gates. Bring this ledger up to date with each focused implementation commit.

**Engineering rationale:** Preserve what actually happened, including the rejected clock experiment, failed long capture, instrumentation masking the DMA symptom, initial report event-limit refusal and unresolved early capture diagnostics. Distinguish nominal loop rate and section timing from independently measured whole-SDK CPU/WCET. The under-1% 1 kHz goal and 2-microsecond masking goal are not marked complete.

**Validation and preservation:** Final Python570passed/9skipped, native60/60, legacy11/11, bridge79/79 and repository/whitespace checks passed. The graph was refreshed. A local ignored archive contains605entries, exact firmware/maps, per-member hashes and both passing/failing evidence; its ZIP CRC check passed. Archive SHA-256: `116d23ceb0f83c9f24c6aef8de4d059182af41deac9227c92583f0d337db8355`. Personal untracked material was not staged and no remote action was taken.

**References:** `docs/reports/f401-sdk-optimization-2026-11-13.md`; `.cleanup-preservation-2026-11-13/sdk-optimization-final-evidence-20261113.zip`; local final verification logs. The hardware report remains the authority for the measurement limitations.

## 247. perf(protocol): preserve the event workspace when loss is unchanged

Commit: `754df2d`.

**Intent and changes:** Avoid constructing an unchanged LOSS snapshot over the selected ring-head event, then rereading the same head. Compare the four cumulative loss counters under the existing lock and leave the workspace intact when unchanged. Keep the reread for changed-loss event delivery and every flight export frame.

**Engineering rationale and trade-offs:** Stage measurements showed repeated locked ring copies among frame-preparation costs. Ordinary producers append and the service guard excludes another consumer/reset, so the already copied head remains valid. This does not cache a dynamic provider or change capacity, wire bytes, delivery cadence, failure accounting or DMA ownership. Actual profiling images add eight flash bytes and use unchanged static RAM. The small gain does not meet the CPU goal.

**Validation:** The new performance regression failed before the change and passed after, covering ISR append after head selection, exact sequence/arguments and growing drops after LOSS without starving events. Host-debug CTest passed 61/61; ten focused protocol/storage/health/flight Python checks passed; repository and whitespace checks passed; Graphify refreshed. Fresh same-workload nominal 1 ms section sums changed 3.01675%→2.95690% FreeRTOS and 2.76669%→2.70553% bare metal with zero record-call errors. These are inclusive sections, not certified total CPU. Further physical capture/resource checks remain part of the final checkpoint.

**References:** `sdk/src/protocol/metadata.c`, `sdk/src/recording/ring.c`, `sdk/src/core/lifecycle.c`; `tests/unit/test_metadata_steady.c`; `docs/reports/f401-sdk-performance-continuation-2026-11-13.md`; exact baseline/steady-head ELFs/maps and raw counters under local `build/hardware-session-20261113-next/`.

## 248. perf(protocol): reuse the current epoch clock snapshot

Commit: `8d7339f`.

**Intent and changes:** Use the coherent clock snapshot already acquired by preparation when the selected event has that same epoch. Retain the locked historical lookup and announced-context eviction fallback for older queued epochs.

**Engineering rationale and trade-offs:** Frequency/reason do not change within an epoch, so a second historical lookup copies the same context and repeats locking. This uses a local snapshot rather than a new mutable-state cache. No invalidation contract, public API, buffer, replay interval or masked batch is added. Measured profiling images grow another eight flash bytes with unchanged static RAM. Code placement affects unrelated measured sections too; section differences are not attributed entirely to the removed call.

**Validation:** The extended regression failed on the previous implementation at the redundant context-call assertion, then passed while also verifying an old queued epoch still advertises its historical frequency. All 61 native tests and eight focused protocol/health/flight integration tests passed; Graphify refreshed. Same-workload 1 ms section sums changed 2.95690%→2.92218% FreeRTOS and 2.70553%→2.67336% bare metal, with zero record-call errors. Total CPU, final stack/mask and broader hardware acceptance remain open.

**References:** `sdk/src/core/clock.c` epoch/history rules; `sdk/src/protocol/metadata.c`; `tests/unit/test_metadata_steady.c`; local `profile-results-steady-head.json`, `profile-results-current-context.json` and corresponding exact ELFs/maps; continuation measurement report.

## 249. perf(protocol): fold four CRC bytes per loop

Commit: `85e88d7`.

**Intent and changes:** Amortize loop branches over four algebraic CCITT byte updates, retaining a zero-to-three-byte tail, byte-only source access and no lookup table or static RAM.

**Engineering rationale and trade-offs:** Physical microbenchmarks rejected both read-only nibble/byte tables as slower on this F401. Two-byte unrolling helped less than four-byte unrolling. The 74-byte retained CRC failed a 900-cycle experimental budget at approximately 993 cycles; the new production function passes at approximately 828 cycles. Actual profiling images add 132 flash bytes, no data/BSS and an additional eight saved-register stack bytes in the CRC function. This explicit flash/stack trade-off buys a modest CPU reduction; it is not a universal MCU recommendation or a certified total-CPU result.

**Validation:** Independent bitwise reference checks retain all 65,536 two-byte inputs and lengths 0–257 and add 327,680 unaligned block/tail cases over all two-byte state prefixes, input immutability and NULL/zero length. Frozen wire, in-place/overlap, all 61 native and eight protocol/health/flight checks pass. Same nominal 1 ms section sums changed 2.92218%→2.82706% FreeRTOS and 2.67336%→2.57944% bare metal, with no record-call errors. Actual Arm disassembly confirms the loop and stack trade-off; Graphify refreshed. Final physical resource/capture checks remain separate.

**References:** `sdk/src/protocol/v2_framer.c`; `tests/unit/test_v2_protocol.c`; local CRC microbenchmark source, exact ELFs/maps, `profile-results-crc-isolated.json`, `profile-results-crc-unroll.json`, `profile-results-crc-production-four.json` and `profile-results-crc-four.json`; continuation report. The experimental runner's CRC percentage field is meaningless and excluded from all utilization claims.

## 250. test(protocol): respect steady-state fixture configuration

Commit: `266bf97`.

**Intent and changes:** Derive the expected LOSS sequence from the configured record capacity. Register the two-event steady-state fixture only when application records, 128-byte frames and more than two ring slots satisfy its scenario; other configurations retain the general tests.

**Review finding and decision:** Independent review found no production correctness defect, but identified the hard-coded 16-slot sequence expectation. Treat the false failure on valid trace configurations as an important test regression and fix it in this verification pass. This changes test applicability, not SDK feature availability or a resource/CPU gate. Physical timing/accounting/capture acceptance was outside the review and remains independently reported.

**Validation:** Actual trace capacity32/frame128 failed at expected sequence18 (actual34) before the correction, then passed. Minimal host-debug passes61/61. Trace frame54 compiles/runs the real protocol regression and explicitly excludes the two-event fixture. Full Python passed570/9skipped at the final production-source checkpoint; all legacy11 and bridge79 checks passed. No empty CTest execution is counted as a pass.

**References:** independent review of a8667bf..85e88d7; `tests/unit/test_metadata_steady.c`; `tests/unit/CMakeLists.txt`; local trace32 red/green and trace54 build/test logs under `build/hardware-session-20261113-next/`.

## 251. docs: record F401 performance continuation and evidence

Commit lookup: `git log --oneline --grep="docs: record F401 performance continuation and evidence"`.

**Intent and changes:** Record the continued fixed-workload optimization, rejected CRC/store candidates, stage and overlap/calibration probes, exact image/stack/masking costs, normal/overload/reopen captures, independent review and still-open gates. Retain the short continuation design/plan and update the current progress notice without replacing historical reports.

**Engineering rationale and trade-offs:** Three focused production changes lower inclusive 1 ms section sums from 3.01675% to 2.82706% FreeRTOS and 2.76669% to 2.57944% bare metal. They add 148 flash bytes, unchanged static RAM and eight CRC saved-register stack bytes. Matched task snapshots remain 92/296 bytes; new startup/MSP snapshots 136/152. Mask probe 421 cycles (5.01 us) does not establish 2 us. Overlap-aware raw bodies 2.73830%/2.75770% still omit boundaries and include instrumentation: total CPU and under 1% remain open. These measurements do not prove the target impossible.

**Capture evidence and limitations:** Final normal FreeRTOS 120 s decoded 121,366 events without diagnostics/gaps/device LOSS. Bare metal 60 s and overload 10 s retain early CRC and ending truncation. Raw prefixes splice pre-reset high-sequence partial frames into low-sequence new streams; adapter/driver attribution is unresolved. Two no-reset reopen 10 s captures have no CRC/gaps/LOSS but ending truncations. The overload's target 94 rejected calls match cumulative LOSS 94 with no failed DMA frames/records. Failed evidence is retained, with no raw-byte filtering or decoder relaxation. Full disconnect/error/soak and broader-device gates remain open.

**Validation and preservation:** Python 570 passed/9 skipped at final production source; legacy 11/11; bridge 79/79; host-debug configure/build/CTest 61/61; trace 32 and trace 54 targeted checks; repository 394 paths/262 immutable files/96 links/11 source lists; whitespace and final Graphify refresh passed. Independent review found no runtime defect; its test-capacity issue was reproduced/fixed in 266bf97. The new local archive has 816 entries; ZIP CRC and every member SHA-256 were verified, and the preceding archive hash is unchanged. New archive SHA-256: 585c89ba7a982286a017fbfd477b102ad6fdc875be5eae8b350b9440f159c26d. The board was restored after MSP experiments to the exact normal reference ELF fb4cee893d6ddbdb8c4c77d63d684288a1bf0cd0f7ed29fde41ca9845705bc6a, then observed in the reopen captures. No push, publication, branch/worktree cleanup or personal-file staging.

**References:** `docs/reports/f401-sdk-performance-continuation-2026-11-13.md`; continuation design/plan; exact source/disassembly and raw evidence under `build/hardware-session-20261113-next/`; `.cleanup-preservation-2026-11-13/sdk-performance-continuation-evidence-20261113.zip`; `final-evidence-receipt.json` and `final-board-state.json`. Final report/ledger stay outside the evidence ZIP to avoid self-referential hashes.

## 252. fix(generator): defer DWT capability checks to the clock port

Commit lookup: `git log --oneline --grep="fix(generator): defer DWT capability checks to the clock port"`.

**Intent and changes:** Remove the F401 owned-initializer's early DWT capability read. The existing DWT clock port already enables trace access before checking capability and enable readback; the generator now delegates that operation to it.

**Evidence and rationale:** A newly generated external F401 application linked but initially captured zero bytes. SWD showed initialization NOT_READY with peripherals still disabled; a debugger-influenced run could initialize. A native fake register accessor asserts if DWT is read before trace access, reproducing the ordering fault before the fix. This follows the same port contract established by the earlier857070e clock fix, without changing compiler flags or taking an application task.

**Validation:** Local regression under ignored `build/guided-integration-20261114/test_owned_clock_gate.py` failed before and passed after; with existing owned-generation checks,6 tests passed. Actual generated firmware then decoded12,127 events/12,103 frames in12 seconds, no CRC errors, frame/record gaps or device LOSS, plus one final truncation (metadata_current false). Raw SHA-256:8fa6a4398a105548f3b67cc206a51ceae22a7405b792cbd69b201cc90ddf8ae2. Exact failed/successful sources/ELFs/maps/captures remain local. The normal FreeRTOS reference was restored. Native checks and one physical capture do not prove all boards or cold-start conditions.

**References:** `hardware/templates/owned/stm32f4/owned_init.c.tmpl`; `sdk/ports/cortex_m/clock_dwt.c`; local failed clock-gate ELF/debug output and generated-f401-clock-fixed capture. New tests are intentionally not tracked, per the user's2026-11-14 instruction; existing tracked tests are preserved. No push/publication.

## 253. feat(cli): discover selected embedded project settings

Commit lookup: `git log --oneline --grep="feat(cli): discover selected embedded project settings"`.

**Intent and changes:** Add bounded local CMake/PlatformIO discovery with selected build/environment evidence for CPU, ABI, FPU, device and RTOS. Support explicitly selected out-of-tree compile databases; distinguish active sources from filename candidates. No scan-time script execution, dependency traversal or network access.

**Rationale and limits:** Unknown and conflicting settings remain explicit instead of being filled by unrelated sources. RTOS absence does not establish bare metal. PlatformIO generated/interpolated configurations can remain incomplete; this module does not implement their source integration.

**Validation:** Fifteen ignored local discovery cases passed, including real Windows junction rejection, source/env selection, conflicts, limits, inactive RTOS headers and external build metadata. Existing full Python 491/9 skipped, bridge 79, native CTest 61 and legacy 11 passed at the integrated source checkpoint. New regression scripts remain under ignored `build/guided-integration-20261114/`, per user instruction; existing tracked tests unchanged.

**References:** `host/cli/src/rtostwin_cli/discovery.py`; local `discovery_checks.py` and final-scan JSON; guided integration design/plan. No push/publication.

## 254. feat(cli): apply reversible application integration transactions

Commit lookup: `git log --oneline --grep="feat(cli): apply reversible application integration transactions"`.

**Intent and changes:** Add exact plan previews, SHA-256-bound originals/outputs, verified backups, exclusive cooperating lock and journal stages, idempotent apply, status and byte-exact undo. Refuse stale plans, aliases, junctions/hardlinks, malformed/tampered state, modified-file undo and interrupted replay. Snapshot caller plans before parsing; publish new files with atomic create-if-absent.

**Rationale and trade-offs:** A bounded transaction can undo its own changes without deleting personal work. Ordinary errors roll back only still-owned bytes. Existing-file replacements cannot compare-and-swap against arbitrary editors: writers must stay idle during apply/undo. Unsupported no-replace filesystems fail safely; no overwrite fallback is used.

**Validation:** Twenty-four ignored transaction checks ran: 23 passed, one Windows symlink-privilege skip. Actual junction, hardlink and NTFS short-name alias tests passed, with injected I/O/rollback, caller-mutation, new-file collision and lock-race regressions. Existing native application apply/build/decode/undo restored exact source/CMake bytes. No new tests tracked.

**References:** `host/cli/src/rtostwin_cli/integration_transaction.py`; local `transaction_checks.py` and final-transaction log. No push/publication.

## 255. feat(cli): integrate existing CMake firmware with guided setup

Commit lookup: `git log --oneline --grep="feat(cli): integrate existing CMake firmware with guided setup"`.

**Intent and changes:** Register scan/integrate commands; import unique build/entry/anchor facts in guided mode and retain explicit manual/flag modes. Generate application-local callbacks or reviewed F401 UART/DWT wiring and optional single-core FreeRTOS 11.1.0 scheduler hooks. Preview/apply/saved plans, exact build-root preflight and build-only verification remain separate from runtime proof. Existing project clocks, compiler flags, task periods and allocation stay application-owned.

**Rationale and trade-offs:** Conservative source edits refuse conditional/spliced/wrapped startup and ambiguous service sites; existing hooks/drivers require composition. Initialize before tasks. New scheduler presets openly use 64 slots/512-byte frames/16 records per service, versus minimal 16/128/4, and expose overrides. This changes new integration presets, not SDK defaults or performance evidence. PlatformIO scan is useful but its automatic integration and Teensy-specific transport are not implemented. No universal support or CPU/resource certification is claimed.

**Validation:** Independent review fixes cover conditional edits, CMake comments, exact build HOME, malformed saved plans, startup order and ordinary Arm toolchains missing SDK metadata. Local planner/source/command/scheduler checks passed; actual external native app compiled, emitted/decoded 30 events with no diagnostics/gaps/LOSS and undid byte-exactly. Actual pinned FreeRTOS F401 built under both existing SDK and independent Arm toolchains. Final generated F401 1 kHz workload at explicit 2 Mbaud/64/512/16 decoded 48,460 events in 12 seconds with no diagnostics/gaps/LOSS and current metadata. Earlier overloaded captures remain; no denominator/workload changes. Rebuilt ELF matches the captured image. The normal reference was restored. Existing 491 Python +79 bridge, 61 CTest and 11 legacy checks passed; new tests remain ignored.

**References:** `integration.py`, `source_edits.py`, `project_commands.py`, CLI/configuration wiring; local plans, source checks, ordinary-toolchain log and generated-freertos-scheduler-2m-budget16 capture; guided integration report. No push/publication.

## 256. feat(cli): add an interactive terminal workspace

Commit lookup: `git log --oneline --grep="feat(cli): add an interactive terminal workspace"`.

**Intent and changes:** Open a framed local workspace on no-argument terminal launch or explicit shell command. Add slash commands, selected project context, optional command/path completion, in-memory history and coral/cyan styling. Route guided/manual integration through the same CLI services; preserve standalone configuration, plain/ASCII fallback and piped JSON commands. Pin optional terminal packages without mandatory dependencies.

**Reference and limits:** Used the explicitly requested reverse-engineer-anything skill through its documented REA fallback on installed Claude Code 2.1.224. Shipped Bun inventory/extraction and bounded static cues supported reference choices; whole-module JS parsing exhausted its heap and returned partial evidence. No interactive Claude/plugin initialization or exact runtime-copy claim. Product code/branding are original; extracted reference bytes remain ignored/local. No model/login/network/shell escape or launch-time files.

**Validation:** Eleven ignored terminal regressions, enhanced framed-prompt virtual input/history smoke, stdlib-only fallback and compilation passed. Existing CLI suite passed as part of the 491-test Python gate. Independent final review found the missing Arm metadata issue fixed in the preceding integration change; ordinary toolchain link and matching captured ELF verified. All tests remain local/untracked as requested.

**References:** `terminal.py`, no-argument/shell routing in `cli.py`, `pyproject.toml` terminal extra; local REA evidence records and terminal checks; implementation report. No push/publication.

## 257. docs: document guided integration scope and verified evidence

Commit lookup: `git log --oneline --grep="docs: document guided integration scope and verified evidence"`.

**Intent and changes:** Add the project-integration user guide, implementation report and approved design/plan; link the new workflow from CLI documentation, current status and README. Describe both integration modes, actual automatic edits, callback/resource contracts, supported CMake/F401/FreeRTOS scope, overload tuning, plain/JSON behavior and exact undo. Keep automatic Teensy/PlatformIO and full MCU/health instrumentation limitations explicit. Correct README's obsolete statement that all portable SDK work is future.

**Evidence and trade-offs:** Final generated F401 capture SHA-256 `089863c72c1791b0ff483a33c689fa7818c362b304626c6880c15fa211367148` decoded 48,460 events/6,208 frames in 12 seconds with no diagnostics/gaps/LOSS and current metadata. Capacity/service/baud changes are disclosed and are not a CPU optimization claim. Initial clock-gate failure and overloaded raw captures remain. One intermediate budget-four ELF/map/flash log was overwritten during local fixture reuse; its raw capture/report remain, and no exact binary provenance is invented. The normal reference ELF was restored. REA parsing limitations and original UI branding are documented.

**Verification and preservation:** 491 Python passed/9 skipped, bridge 79 passed, host-debug configure/build/CTest 61/61, legacy 11/11. New ignored checks: discovery 15, local pytest 45, transaction 23 passed/one privilege skip; native real-frame flow, ordinary Arm toolchain and enhanced/stdlib terminal smokes passed. Final planner/native checks passed after review fixes, with the rebuilt F401 ELF matching the captured binary. Repository checks: 394 original paths, 262 immutable files, 102 active links, 11 native source lists. Graphify refreshed to 2,088 nodes/4,284 edges; whitespace checks passed.

**Archive:** `build/guided-integration-evidence-20261114.zip`, 378 members; ZIP CRC and all member SHA-256 checks passed. Archive SHA-256 `5c4cf7b56add5ab76d33aaffdaad62822bda8f7abc91abdfb8620664802734fd`; source checkpoint `94d992a`. Proprietary extracted reference modules are omitted; local REA evidence/digests retained. Report/ledger remain outside the archive to avoid self-reference. No new tests/evidence or personal files staged; existing tracked tests unchanged. No push/publication.

**References:** `docs/guides/project-integration.md`; `docs/reports/guided-integration-2026-11-14.md`; approved guided-integration design/plan; local evidence receipt and board-state JSON.

## 258. feat(cli): match compact terminal layout and animate work

Commit lookup: `git log --oneline --grep="feat(cli): match compact terminal layout and animate work"`.

**Intent and changes:** Follow the user's supplied Claude Code screenshot: compact orange block mascot/header, muted version/path, open initial canvas, thin prompt rules, no boxed welcome/cyan slogans or reversed footer. Keep inline scrollback and existing commands. Add a rotating orange asterisk with measured elapsed command time during scans/integration/build/capture/report work. Serialize animation/output, pause for partial-line questions, resume after input, and restore the cursor/stop the thread on completion, failure or interruption. No artificial delay/percentage, model login, new dependency or MCU change.

**Rationale and limits:** Retain prompt-toolkit editing and the main-thread command/interrupt path instead of introducing an alternate-screen application. The supplied screenshot establishes appearance; exact Claude frame timing was not measured. NO_COLOR, redirected/plain/dumb terminals and RTOSTWIN_NO_ANIMATION=1 disable animated escape output. Long enough real operations animate; fast ones are not delayed to display a spinner. Version comes from SDK metadata. Font fallback remains terminal-dependent.

**Validation:** Ignored RED/GREEN motion/style tests passed 16 cases, including animation frames, question pause/resume, main-thread input restoration, interrupts, cursor/thread cleanup, tiny widths, preferences and non-reversed prompt styling. With existing entrypoint/capture/analysis/configuration checks, 42 passed. Ten earlier routing/fallback tests passed; one obsolete panel-content assertion was deliberately excluded and superseded by compact-layout checks, without modifying the historical test file. Real Windows ConPTY launch/help/exit and actual builtin-input pause/resume were observed; optional prompt virtual-input smoke passed. Required legacy 11/11, bridge 79 and host-debug configure/build/CTest 61/61 passed; repository preservation and whitespace checks passed. No hardware flash/capture needed for this terminal-only change.

**References and preservation:** `terminal.py`, `terminal_activity.py`, terminal-motion plan and updated integration guide. New tests, ConPTY observation, raw animation frames and illustrative PNG/GIF previews stay under ignored `build/terminal-motion-20261114/`; previews render actual header/status values and are not screenshots. Prior evidence and tracked tests are unchanged. Focused local commit only; no push/publication or personal-file staging.

## 259. feat(cli): add a green ring mascot with hover motion

Commit lookup: `git log --oneline --grep="feat(cli): add a green ring mascot with hover motion"`.

**Intent and changes:** Adapt the user's supplied cyan broken concentric rings/centre dot into a light-green terminal-cell logo, replacing the Claude-shaped mark. Centralize #a6e3a1 for the logo and existing rotating work indicator. Mouse entry/movement turns the rings and leans the centre, then settles; leaving eases back. Render the live header in a dedicated prompt-toolkit control so mouse events have correct positions, and hide it on acceptance to avoid accumulating banners. Preserve completion, history, main-thread commands and work-indicator input/cancellation behavior.

**Rationale and limits:** PromptSession strips mouse callbacks from multiline prompt fragments; that attempted path was caught by a parser-to-handler regression and replaced with a real FormattedTextControl. Frames are scheduled only during a short reaction, with no idle refresh loop. Terminal mouse-move reporting and Unicode glyphs are required for hover; plain/NO_COLOR/no-animation fallbacks remain static. RTOSTWIN_NO_MOUSE=1 retains native terminal selection while preserving work animation. Shift-selection bypasses application mouse capture in compatible terminals. The 12-column/six-row cell adaptation is not a pixel-identical raster image; appearance depends on fonts. No network, extra runtime dependency or MCU change.

**Validation:** 38 focused entrypoint/capture/analysis/configuration and new mascot/color tests passed, including actual SGR mouse packets through prompt-toolkit, frame changes, pointer leave, Ctrl+C recovery, header hiding, tiny widths and preference fallbacks. Another 25 prior motion/routing checks passed; two obsolete earlier header-content assertions were excluded and superseded without changing historical test files. Optional prompt input and stdlib-only launch smokes passed. A Windows ConPTY launch received an SGR hover packet and visibly repainted logo cells; help/exit and mouse-mode teardown were observed. Required legacy 11/11, bridge 79 and host-debug configure/build/CTest 61/61 passed. Repository checks preserved 394 original paths, 262 immutable files, 102 links and 11 source lists; whitespace and Graphify refresh passed (2,142 nodes/4,354 edges).

**References and preservation:** `terminal_mascot.py`, live-header changes in `terminal.py`, shared work-indicator accent, orbit-mascot plan and integration guide. New tests, raw ConPTY observations and actual-frame illustrative PNG/GIF previews stay ignored under `build/terminal-green-20261114/`. Prior raw evidence and existing tracked tests are unchanged. No hardware experiment was needed. Focused authorized local commit only; no push, publication or personal-file staging.

## 260. fix(cli): sharpen the ring logo with solid square pixels

Commit lookup: `git log --oneline --grep="fix(cli): sharpen the ring logo with solid square pixels"`.

**Intent and changes:** Replace the sparse Braille-dot mark with a square 32×32 pixel raster, encoded only as full-width solid half/full blocks (▀/▄/█) in 32 columns and 16 rows. Increase stroke weight and add rounded arc caps while keeping gaps between all eight ring segments and the centre dot. Derive header spacing/text alignment and pointer bounds from the larger mark; omit the whole mark on narrow/short viewports instead of clipping it. Preserve light green, hover easing, work animation and all project commands.

**Rationale and trade-offs:** Dotted glyph gaps made the earlier mark look faint. An intermediate quadrant approach produced poor-looking previews and was rejected before commit; the final renderer uses square pixels matched to customary 1:2 terminal cells. A larger mark costs header space but removes dotted gaps and avoids stretched geometry. Small viewports keep the text header. No new dependencies or MCU changes.

**Validation:** 34 focused existing CLI and solid/color regressions passed, plus seven existing hover/input/preference tests. New checks decode the block raster, verify equal horizontal/vertical extent, ensure nine disconnected components (eight arcs plus centre), full-size header preservation, extended hover bounds, settle behavior and short-window fallback. Three obsolete tests for the former 12×6 geometry were excluded without altering historical files. Actual Windows ConPTY launch displayed the solid mark; an SGR mouse-move packet repainted it and exit restored mouse modes/cursor. Required legacy 11/11, bridge 79 and host-debug configure/build/CTest 61/61 passed; repository checks, whitespace and Graphify refresh (2,152 nodes/4,365 edges) passed. No hardware action was needed.

**References and preservation:** `terminal_mascot.py`, responsive header changes in `terminal.py`, updated integration guide; ignored `build/terminal-solid-20261114/` tests, native terminal observation and final actual-frame illustrative previews. Existing tracked tests, personal files and prior-session evidence are unchanged. Focused authorized local commit only; no push/publication.

## 261. fix(cli): render a smooth image logo in supported terminals

Commit lookup: `git log --oneline --grep="fix(cli): render a smooth image logo in supported terminals"`.

**Intent and changes:** Replace the rejected enlarged character raster with a compact light-green segmented-ring SVG and thirteen transparent 144px PNG poses, displayed at approximately 72px. A bounded Kitty capability query and terminal cell-size reply gate image output. Preserve aspect ratio, unrelated typeahead, prompt editing and session history; tilt the whole mark on hover without rearranging its rings. Own and delete only the CLI image ID, repaint after layout/scroll, and retain a compact text header when images/color are unavailable or the viewport is too small. Remove the obsolete character renderer. Package assets explicitly, retain the green work indicator and provide a build-time Chromium rasterizer; no editor, network or browser dependency at runtime.

**Evidence and limits:** Installed VS Code 1.146.0 returned a real graphics acknowledgement and a nine-column/four-row slot. An isolated development-host extension used the official Terminal API with user extensions disabled. Actual renderer screenshots show the smooth PNG; an SGR hover packet changed pose 6 to 2, leaving restored 6, `/help` moved the single image to row 20 and `/exit` removed it. Screenshots were captured through the isolated Electron renderer's CDP endpoint after the native screenshot helper failed to connect; these are actual VS Code renders, not HTML mockups. Initial harness runs inherited NO_COLOR/TERM=dumb and correctly fell back; the corrected harness used normal terminal preferences. Synthetic mouse input verifies the terminal/parser/render path, not a human pointer gesture. Figma skill files appeared after installation but callable Figma tools were not exposed in the session; no Figma authoring is claimed.

**Validation:** 41 focused CLI/graphics tests passed, including fifteen new ignored checks for bounded PNG transport, probe/error parsing, geometry, owned cleanup, typeahead replay, complete poses, coherent motion and text fallback. Independent review found initialization failures bypassed input cleanup; an ExitStack now owns input immediately, and recoverable probe I/O failure retains consumed keys and selects the text fallback. Fault-injection checks cover cleanup on exceptions/Ctrl+C and partial-query typeahead preservation. Nine prior work-animation/input/preference checks, the enhanced prompt smoke and a stdlib-only workspace smoke passed. A freshly built wheel contains all fourteen logo assets and omits the obsolete renderer. Required legacy 11/11, bridge 79, host-debug configure/build/CTest 61/61, repository preservation and whitespace checks passed. Graphify was refreshed after the code changes. No firmware or hardware changes were needed.

**References and preservation:** `terminal_graphics.py`, `terminal.py`, package assets, `tools/render_terminal_logo.mjs`, terminal-image plan and integration guide. Source/protocol references: [VS Code image support](https://code.visualstudio.com/updates/v1_110), [terminal settings](https://code.visualstudio.com/docs/terminal/advanced), [Kitty graphics protocol](https://sw.kovidgoyal.net/kitty/graphics-protocol/). Backed up the local untracked workspace settings before adding only enableImages/windowsUseConptyDll; retained STM32 values. New checks, profiles and native screenshots remain ignored under `build/terminal-image-20261114/`; existing tests/evidence/personal files are unchanged. Closed only the isolated test instances; the user's VS Code remained open. Focused authorized local commit; no push/publication.

## 262. fix(cli): integrate Figma orbit motion without frame replacement glitches

Commit lookup: `git log --oneline --grep="fix(cli): integrate Figma orbit motion without frame replacement glitches"`.

**Intent and final changes:** Use the user's [Figma Orbit Mark](https://www.figma.com/design/aWuKuHk9ByLvYh1Z2PMwnQ?node-id=2-2), retaining its exported 264px SVG without redrawing paths. Read the actual idle/hover variants and prototype reaction through the connected Figma Plugin API: independently rotate outer/middle/inner rings clockwise 92/-116/74 degrees about (132,132), keeping the dot fixed, with a 0.699999988-second ease-in-out hover/return. Package the source/motion manifest and 25 transparent 144px PNG poses for the existing approximately 72px slot. The build-time rasterizer scales a wrapper around the unchanged SVG and transforms only its named ring groups. Preserve preferences, input/history, shared green work animation and command behavior; no runtime Figma/browser/network dependency.

**Root causes and architecture:** Earlier traced curves were uneven, the tiny whole-mark tilt differed from the desired motion, and repeated a=T transfers replaced active image data. Actual xterm testing then exposed limitations absent from the Kitty specification: lowercase deletes free cached data, and overwritten tiles evict old source data. A cache-only implementation passed protocol mocks but became stuck on return; that failed native run is retained. VS Code now uploads each changed pose under an inactive owned ID before placing it, keeping the current image visible during decode. Unchanged redraws send only a placement; true Kitty retains cached poses and uses place-before-hide. Full screen clears/resizes invalidate the owned cache before repaint. Review caught Ctrl+L placement suppression; forced re-placement and reset invalidation resolve it.

**Validation:** Seven new ignored Figma/transport regressions passed after observed RED runs, including source fidelity, timing, interrupted reversal, within-mark movement, reduced motion, owned cleanup, forced redraw and xterm eviction behavior. With existing CLI checks, 33 passed; twelve earlier probe/typeahead/transport checks and nine work-animation checks passed. Three obsolete thirteen-pose/tilt assertions were excluded and superseded without editing historical tests. Enhanced prompt and stdlib-only smokes passed. Native VS Code 1.146 testing used actual renderer mouse events, not injected SGR alone: 24 captured frames had five distinct visible poses and 4,375–4,397 green pixels, with no blank frames; endpoint comparison returned to packaged pose zero. Ctrl+L and resize retained pose zero, and help/exit paths were checked. Captures sampled the animation rather than measuring a guaranteed playback frame rate. Independent final review found no remaining important defects. Required legacy 11/11, bridge 79, host-debug configure/build/CTest 61/61 and repository preservation checks passed. Final wheel packages 25 poses, SVG and JSON; Graphify and whitespace checks refreshed.

**Figma/provenance limits and preservation:** `get_design_context` supplied the SVG and screenshots; `get_motion_context` returned no keyframe tracks for Smart Animate. Exact transition/variant data came from direct read-only Figma API calls, not an invented animation or claimed MP4 export. The user's source file was not edited. A separate blank draft created before the user supplied their file was left unused. New checks and native recordings remain ignored under `build/terminal-round-20261114/` and `build/terminal-figma-20261114/`. References include the supplied Figma nodes 2:2/2:3/2:16 and xterm.js `KittyImageStorage.ts` (source eviction/deletion semantics). Existing tracked tests, hardware, personal files and previous evidence are unchanged. Focused authorized local commit; no push/publication.

## 263. docs: rewrite the project README for current users

Commit lookup: `git log --oneline --grep="docs: rewrite the project README for current users"`.

**Intent and changes:** Replace the outdated compatibility-first landing page with a plain-language introduction, installation, scan/integrate/build/capture/report walkthrough, command table, current support, measured validation, guide links and repository map. Clearly separate device telemetry from flashing, automatic CMake/F401/FreeRTOS support from manual bindings, modern capture from compatibility metrics, and measured evidence from open performance goals. Do not invent license terms or imply production certification.

**Validation:** Full tracked Python tests: 491 passed/9 skipped (the logged duration spans an interrupted host session and is not a performance metric). Bridge79passed, legacy11/11, host-debug configure/build/CTest61/61, repository checks and README local links passed. Graphify refreshed; no firmware, existing tests or evidence changed. New local checks/logs stay ignored under build/readme-merge-20261116. README examples checked against CLI argument definitions and integration/capture guides.

**Merge rationale:** User explicitly requested merging feat/portable-sdk into main locally. Main81f21d8 is a four-commit orphan clean-release history, with no common ancestor. Tree comparison found no main-only files;16 shared files differ and the feature branch contains the current reviewed implementations. Join histories using an explicit unrelated-history merge with feature-side conflict resolution, preserving both ancestries and the feature tree; then fast-forward main. Retain branches and personal/untracked files; do not push or publish. Post-merge tree identity plus native/bridge/preservation checks verify the result. References: README.md, project integration guide, portable SDK progress, build/readme-merge-20261116/tree-comparison.json.

**Post-merge completion (2026-11-16):** Merge f88e1a9 preserves both unrelated ancestries; its tree exactly equals README checkpoint3407e38. Main was fast-forwarded and native configure/build/CTest61/61, bridge79 and repository checks passed again. Read-only review confirmed CLI examples/support/links; a follow-up documentation commit (lookup: `docs: clarify optional terminal enhancements`) clarifies that the terminal extra enhances an existing plain workspace. New tests/evidence and personal files were not staged. No remote push. Feature branch retained.

## 264. docs: make the README a getting-started guide

Commit lookup: `git log --oneline --grep="docs: make the README a getting-started guide"`.

**Intent and changes:** Give first-time users a result before they need hardware. Document installation, a bundled offline report, integration preview and apply, firmware build and flash, serial capture, and report inspection. Describe supported board and project combinations, SDK profiles, development commands, and the license status of this checkout.

**Rationale:** The native fault fixture gives users a reproducible introduction to the report command. The integration walkthrough uses a separate preview and apply so users can inspect the generated edits. The F401 capture and section timing are reported with their own workloads and limits.

**Validation and references:** The CLI reported six validated frames and one retained panic from the bundled fixture. CLI help confirmed the integration options. Legacy suites passed 11/11, bridge tests passed 79/79, host-debug CTest passed 61/61, and repository and whitespace checks passed. References include the project integration and offline analysis guides and the F401 guided integration and performance reports.

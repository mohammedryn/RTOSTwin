# Guided project integration and terminal workspace

Implemented on `feat/portable-sdk` on 2026-11-14 in the existing checkout.
The [user guide](../guides/project-integration.md) is the supported product
contract. This work improves integration; it does not complete the SDK's
under-1% CPU, resource certification or multi-vendor hardware release gates.

## Delivered behavior and scope

Bounded local discovery reads the selected CMake compile database or PlatformIO
environment without executing build scripts. Facts retain evidence and
confirmed/inferred/unknown/conflict status. Explicit external build metadata is
supported, while external dependency trees, links, archives and caches are not
traversed. Unused RTOS sources do not establish an active kernel; absence of
evidence does not establish bare metal.

CMake integration supports existing application callbacks and the reviewed
84/42 MHz F401 DWT/USART2-DMA binding. It generates app-local runtime/configuration
and build files, inserts startup/service calls at conservative supported sites,
and optionally composes reviewed single-core FreeRTOS 11.1.0 scheduler hooks.
Existing hooks/IRQ drivers, ambiguous source and preexisting tasks require
explicit composition rather than silent takeover. No extra task or heap is
required. Existing kernel PUBLIC build settings are inherited by the adapter.

Guided mode imports unique known choices and asks about uncertainty/resources;
manual mode asks applicable settings explicitly. Scripted flags, JSON,
saved plans, previews and explicit existing-build verification remain available.
Hash-bound transactions retain byte-exact backups, lock/journal stages and
reversible edits. They reject stale inputs, path aliases/reparse points,
hardlinks, tampered plans/backups and modified-file undo. New files publish
without replacing a concurrent collision. Existing-file replacement still
requires editors and build/configuration writers to remain idle: a cooperating
lock cannot provide an OS compare-and-swap against arbitrary external writers.

The terminal workspace supplies original coral/cyan framing, slash commands,
project context, command/path completion and session history. Optional packages
are pinned; standard-library and ASCII fallbacks remain. No model, network,
login, shell escape, first-run file creation or source upload is added.
Launching without arguments opens the workspace only on a terminal; piped use
prints help. `/manual` integrates a project; `/configure` retains low-level
standalone generation.

**Still unsupported:** automatic PlatformIO/Arduino/Teensy build injection and
a Teensy-specific transport; arbitrary vendor drivers, CMake macros/subdirectory
target discovery, arbitrary RTOS versions, automatic queue/mutex/health/fault
instrumentation and arbitrary C control flow. PlatformIO can be scanned.
The MCU-neutral SDK callbacks remain usable manually on other supported
Cortex-M targets; that is separate from a verified automatic board recipe.

## Physical and native integration evidence

Local scripts, sources, plans, exact ELFs/maps, raw captures and logs are under
ignored `build/guided-integration-20261114/`. No new tests or generated evidence
are tracked, per the user's instruction. Existing tracked tests remain intact.

| Actual application / settings | Observation |
|---|---|
| External native callback application | Real CMake compile/run, 30 events/30 frames, no diagnostics/gaps/LOSS; metadata current; exact source/CMake undo |
| Generated external bare-metal F401, minimal, heartbeat, 921600 baud | 12,127 events/12,103 frames over 12 s; no CRC/frame/record gaps/LOSS; final truncation, metadata not current |
| Generated FreeRTOS F401, 1 kHz tick and task delay, 921600 baud, 16 records/128-byte frames/budget 4 | 24,168 events/6,090 frames; 5,625 record discontinuities, 12 cumulative LOSS reports, final truncation; retained failed capacity case |
| Same generated FreeRTOS application, 2 Mbaud, 64 records/512-byte frames/budget 4 | 48,320 events/12,125 frames; no decoder diagnostics/frame gaps, nine record gaps/LOSS reports; metadata not current; retained insufficient-service case |
| Same application, 2 Mbaud, 64 records/512-byte frames/budget 16 | **48,460 events/6,208 frames over 12 s; no diagnostics, frame/record gaps or device LOSS; metadata current** |

The final raw capture SHA-256 is
`089863c72c1791b0ff483a33c689fa7818c362b304626c6880c15fa211367148`.
The preceding raw hashes are retained in their reports. No failed bytes were
filtered or decoder checks relaxed. Workload tick/task delay and compiler
optimization were unchanged between the scheduler capacity runs. Recorder/frame
capacity, service budget and baud were changed openly; this is **not a CPU
optimization comparison**. The new scheduler integration preset uses 64/512/16;
the existing SDK defaults and the measured reference application are unchanged.
Baud remains an explicit application choice; buffers cannot cure sustained
bandwidth overload.

The initial scheduler and final binary snapshots are retained. One intermediate
2 Mbaud/budget-four ELF/map and flash log were overwritten by the repeated local
fixture run; its raw capture/report remain intact. No exact intermediate-binary
provenance is claimed. Final source/configuration and binary receipts are retained
separately from the raw stream.

The first generated bare-metal capture produced zero bytes. Debugger evidence
and a native fake-register regression isolated an existing owned-initializer
DWT capability read before trace access. `e79ba95` delegates that check to the
clock port, which enables trace before probing. Failed ELF/map and successful
capture are retained. This is the only hardware-template change from the
integration work.

After every board experiment, the script restored the exact normal FreeRTOS
reference ELF, SHA-256
`fb4cee893d6ddbdb8c4c77d63d684288a1bf0cd0f7ed29fde41ca9845705bc6a`.
Restoration logs and board-state receipt are retained. These short physical
captures do not certify cold starts, soak, error recovery, clock/sleep behavior,
stack/CPU bounds, service deadlines or any other MCU/board.

## Claude Code reference evidence

The explicitly requested `reverse-engineer-anything` skill was used through its
documented REA 6.9.0 CLI fallback. Installed Claude Code
2.1.224 is a native Bun 1.3.9 standalone artifact. Its SHA-256 was
`879f0d7e7eee606095051c0c00772fc1de41778f34835a9de43ea8e1caad9afb`.
REA artifact inventory evidence is
`ev_321bff3f06f3166f0d7c838960ad27f0f085ce6a17d7e1ad63219784af478705`;
selected module extraction evidence is
`ev_674cf8eb07e8bca42230c1a4c49db92a6e1dfbf9ad9dbe977d631ce35bef4dee`.
The extracted entry module hash was
`ed545e762e48c98bef86984b642333acbec342c7d707a87289e7059035b578af`.

`--version`/`--help` and bounded static text cues supplied reference information
about interactive default, slash commands, welcome/status and keyboard hints.
Interactive Claude was not launched. Whole-module JavaScript analysis exhausted
its 1 GiB parser heap and returned a **partial result, zero parsed modules**
(`ev_4b97f72e6646e9a2cf7db56e39194551b63a1903a3ebc78bb5b85738defd3b42`).
There is no claim of full source recovery or exact runtime UI replication.
RTOSTwin's implementation and branding are original; proprietary extracted
reference bytes stay local and are not copied into product files.

## Verification

Final software and preservation results are recorded in the commit ledger and
local logs: 491 Python tests plus 79 bridge tests passed, nine Python skips;
61/61 host-debug CTest and 11/11 legacy suites passed. New ignored checks passed
15 discovery, 45 source/planner/CLI/terminal/clock regressions and 23 transaction
cases, with one additional transaction case skipped for Windows symlink privilege.
The enhanced editing prompt and standard-library fallback were also exercised.
Independent review reproduced conditional/startup source mistakes,
commented CMake target detection, build-root prefix matching, malformed saved
plan handling and transaction snapshot/new-file races; the changes refuse or
correct those cases. Scheduler initialization after visible task creation is
refused; hidden startup helpers must still satisfy the documented ordering.
New local checks cover discovery, transaction failures/undo, source edits,
planner/scheduler defaults, CLI preflight/JSON, terminal routing/fallback and
the actual external application flow. Build success remains distinct from a
decoded physical stream, and both remain distinct from resource certification.

`graphify update .` refreshed the code graph (2,088 nodes/4,284 edges); repository
checks preserved 394 original paths, 262 immutable files and 11 native source
lists, with 102 active links validated. The new local evidence archive is
`build/guided-integration-evidence-20261114.zip`: 378 entries, ZIP CRC and every
member SHA-256 verified; archive SHA-256
`5c4cf7b56add5ab76d33aaffdaad62822bda8f7abc91abdfb8620664802734fd`.
It includes code checkpoint `94d992a`, local checks, builds and raw captures;
proprietary extracted module bytes are omitted. This report/ledger remain
outside the archive to avoid self-referential receipts.

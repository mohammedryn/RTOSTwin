# SDK Performance Continuation Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans inline for this authorized continuation.

**Goal:** Reduce measured SDK cost while preserving the fixed workload and make
the evidence and remaining total-CPU/resource limits reviewable.

**Architecture:** Temporary isolated measurement firmware locates costs without
editing production examples. Accepted SDK changes retain public contracts and
are committed individually with regressions and measurements.

**Tech Stack:** C99, Python, pinned Arm GNU 13.3.1, FreeRTOS 11.1.0, F401/ST-LINK.

**Spec:** [Design](../specs/2026-11-13-sdk-performance-continuation-design.md).

## Global constraints

- Fixed 84 MHz, minimal, MinSizeRel, 921600 baud, nominal 1 ms workload.
- No API/wire/capacity/latency trade-off, mandatory heap or extra telemetry task.
- Existing checkout only; preserve user files and old evidence; explicit staging.
- Local focused commits authorized; no push, publication or assistant credits.
- Measured sections, estimates and unverified total CPU must be distinguished.

## Review focus

- A producer interrupt must not invalidate the selected ring head or epoch.
- New cumulative loss must still appear without starving event delivery.
- Stop/resume, transport failure, flight and health recovery must retain behavior.
- An optimization must not increase masked work or static buffers silently.
- Fresh results must name exact artifacts; no stale ELF or mislabeled section sum.

## Task 1: Fresh baseline and cost breakdown

- [x] Re-detect board, reproduce unchanged 1 ms profiles and preserve ELFs/maps.
- [x] Instrument an ignored copy for clock, peek/context, loss, encoding, framing
  and ownership costs; retain overhead caveats and raw counters.
- [x] Establish overlap-aware body accounting and empty-boundary calibration;
  keep baseline clock and unmeasured exception costs separate.

## Task 2: Individually justified SDK candidates

- [x] Select a concrete hypothesis from Task 1 and source/disassembly evidence.
- [x] Write/run a failing performance/storage or correctness regression.
- [x] Implement one coherent change; verify focused native and Arm tests.
- [x] Compare on the same hardware/workload; keep or reject with rationale.
- [x] Record exact costs/evidence in report/ledger and commit explicit files.

## Task 3: Final verification and preservation

- [x] Required legacy, bridge, host-debug/CTest, repository, Python and whitespace checks.
- [x] Normal reference capture, recovery, stack/masking checks as applicable.
- [x] Graphify update, exact final firmware/maps and evidence hashes.
- [x] Independent final code review; fix important findings and record limitations.
- [x] Leave normal firmware running, update report/progress/ledger, focused docs commit.

This verification pass is recorded in the continuation report. The under-1%
total CPU goal and the report's remaining resource/hardware gates are still open;
checked tasks here do not mean release acceptance.

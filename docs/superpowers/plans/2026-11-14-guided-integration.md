# Guided Integration Implementation Plan

> **For agentic workers:** Implement inline with scoped parallel components and one final independent review. New tests remain local under build/guided-integration-20261114.

**Goal:** Inspect real application projects, reduce configuration questions,
apply reversible SDK integration, and finish with a polished terminal workspace.

**Architecture:** Read-only discovery produces evidence-rich facts. A planner
generates exact, hash-bound file operations and a preview. A transaction engine
applies/restores them with provenance. Existing configuration/build/capture code
is reused. A terminal workspace is only a front end over these services.

**Tech stack:** Python >=3.11, standard-library CLI and optional installed terminal
support, C99 SDK, actual Arm build/F401 UART verification where relevant.

**Spec:** ../specs/2026-11-14-guided-integration-design.md

## Global constraints

- Work in existing D:/digital_twin on feat/portable-sdk; no push or worktree changes.
- No new tracked tests/generated evidence; preserve existing tracked/personal files.
- Local-only bounded project inspection; no scan-time execution or source upload.
- Never infer usable hardware or bare metal merely from lack/presence of filenames.
- Keep peripheral choice explicit and incomplete integration visibly incomplete.
- No existing SDK default, example workload, heap or task change for host usability.
  New scheduler integrations disclose their separate 64-record/512-byte/16-record
  service preset and expose overrides; this is not a CPU optimization result.

## Tasks

1. Discovery: host/cli/src/rtostwin_cli/discovery.py; JSON scan command. Parse
   compile database and selected PlatformIO environment with source evidence;
   support ambiguity, limits and malformed/path inputs. Local RED/GREEN checks.
2. Transaction: host/cli/src/rtostwin_cli/integration_transaction.py. Exact
   preview/apply/status/undo; hashes, backups, rollback, links and stale edits.
3. Integration planner/CLI: integration.py and cli.py. Import detected facts,
   generate app-local config/build/entry glue using narrow actual recipes;
   manual project integration and separate standalone configure; preview/apply
   and distinct build/stream evidence.
   Validate an external CMake fixture and actual F401 generated integration.
4. Terminal reference and workspace: REA observation of installed Claude Code;
   terminal.py implements no-argument interactive workspace, command history,
   slash completion where supported, plain fallback and unchanged CLI JSON.
5. Final focused checks, required existing suites, Graphify, independent review,
   meaningful F401 capture, evidence preservation and report/ledger commits.

## Review focus

Selected environments and inactive/dependency sources cannot manufacture facts;
malformed input/path aliases must not escape root. A stale/edited file is never
overwritten by apply or undo. Generated CMake references must be quoted and not
execute arbitrary input. User hooks/services and lifecycle ordering remain valid.
Piped CLI commands contain no ANSI or interactive prompts. Build success is not
reported as physical stream success. Unsupported paths retain useful diagnostics.

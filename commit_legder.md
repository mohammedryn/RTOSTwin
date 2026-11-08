# RTOSTwin commit ledger

This file uses the requested filename `commit_legder.md`. It explains intent, implementation decisions, changes, validation and references; it records engineering rationale and trade-offs, not a claim of universal optimality.

Commits are local on `feat/portable-sdk`. Personal files are excluded. No push, publication, Ponytail, Co-Authored-By trailer or assistant credit is authorized. Missing hardware proof remains explicit. Commit hashes are filled by the following ledger update because a commit cannot contain its own hash.

## 01. chore(repo): stop tracking generated validation outputs

Commit: `pending: chore(repo): stop tracking generated validation outputs`

**Intent and problem:** Keep compiler products and interpreter caches out of source control while preserving the existing local files.

**What changed:** Remove 26 named .exe, .o and .pyc entries from tracking; introduce this requested commit ledger. No runtime source changes.

**Design rationale and trade-offs:** Generated products depend on host/tool versions and conceal source provenance. Untracking retains the user?s disk copies and makes repeat builds the source of executable truth. Unique review source is preserved separately in the migration.

**Validation:** P0 already passed 8 native suites and 15 Python tests; all 26 disk files were hash-verified unchanged; repository tracking check rerun after this commit.

**References:** [Approved cleanup](docs/superpowers/plans/2026-11-09-repository-cleanup.md); [inventory](evidence/portable-sdk/migration/inventory.json).


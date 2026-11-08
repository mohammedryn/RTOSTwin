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

Commit: `pending: chore(evidence): preserve exact historical capture bytes`

**Intent and problem:** Make historical proof survive future checkouts without silently changing pure or mixed line endings.

**What changed:** Store exact original bytes for 157 named retained files and disable text conversion for frozen history/protocol/evidence. This is capture representation only, not new algorithms or new measurements.

**Design rationale and trade-offs:** The original working snapshot contains mixed endings that an LF Git blob plus CRLF checkout policy cannot reproduce. Raw storage and scoped attributes preserve the real evidence. The wide file count is one atomic data-preservation concern, not a bulk implementation change.

**Validation:** All 262 immutable hashes match the original snapshot; baseline-derived clean exports with autocrlf=false and true matched 262/262; original personal files remain untouched.

**References:** [Git attributes text conversion](https://git-scm.com/docs/gitattributes); [byte policy](evidence/portable-sdk/migration/checkout-byte-policy.json); [review](docs/reports/repository-cleanup-review-2026-11-09.md).


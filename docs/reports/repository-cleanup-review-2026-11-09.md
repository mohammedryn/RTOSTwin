# P0 cleanup independent review ? 2026-11-09

A fresh read-only reviewer inspected the uncommitted migration checkout, inventory, source/configuration changes, automation, documentation and guarded replay script. No critical data-loss defect was found. Coverage matched all 394 original tracked paths; C changes were include/comment-only; default/test values and bridge algorithms were preserved; white-box C units were compiled once.

## Important finding resolved

The first .gitattributes policy disabled conversion for historical files but 192 retained index blobs were LF-normalized while captured files were CRLF. The defect was reproduced with an isolated proposed Git index and clean exports: 192/262 immutable file mismatches with both autocrlf=false and true.

The destination preflight then caught a separate byte-authority gap before any move: a fresh worktree had normalized 204 original working files differently, including mixed endings. The inventory and unchanged files were reconciled against the external original snapshot. Original C and bridge baselines were rerun in D:/digital_twin (8/8 and 15/15 passed).

The final policy preserves original pure/mixed bytes with -text and explicitly refreshes only 157 retained immutable index entries whose original bytes differ from normalized HEAD blobs. These scoped preservation entries and .gitattributes are staged without committing; no disk evidence is changed. The temporary-index export verification reproduces this exact index plan. Pure-CRLF profiles alone were rejected because mixed endings require verbatim storage. The corrected original-snapshot test failed with 157 mismatches before the named index refresh, then passed 262/262 in both modes. Its clean autocrlf-disabled export passed repository checks, CTest 8/8 and root pytest 15/15.
The reviewer also noted that final progress should be updated after destination replay and fresh verification. That update is part of P0 closure.

## Additional discovery check

Root pytest initially discovered archived Python tests, causing a historical-source SyntaxError and duplicate module import mismatch. Explicit pytest.ini test boundaries now restrict default discovery to active host/tests directories. Root pytest passes all 15 existing tests; historical files remain untouched.

## Limits deliberately outside this review

A1 CPU/DMA/parser/recovery correctness; Arm/board behavior; live Docker/OTLP operation; historical report correctness; future SDK capabilities; and dependency reproducibility beyond the documented baseline. These remain separate gates, not implied passes.

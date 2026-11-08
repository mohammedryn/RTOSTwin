# Approved repository cleanup plan

Approved by the user on 2026-11-09 after repository inspection. Scope is P0 structural cleanup only; SDK additions follow its passing gate. The [PRD](../specs/2026-11-08-portable-sdk-prd-design.md) supplies the starting layout.

- [x] Preserve the dirty workspace, untracked handoff documents, local instructions and personal files with an external rollback snapshot.
- [x] Record all 394 tracked paths and run the existing C and bridge baselines.
- [x] Physically move the sole active agent, host bridge, protocol header, tests, examples and optional metrics integration.
- [x] Separate default/test/application configuration and preserve runtime behavior and frozen v1 bytes.
- [x] Classify old requirements, reports, learning material and generated outputs; preserve distinct historical content.
- [x] Establish explicit native CMake/CTest and root-only CI wiring; update active navigation and launcher paths.
- [x] Finish repository/evidence checks, graph refresh and independent review.
- [x] Apply the verified changes to the requested checkout and rerun the P0 gate there.

No commits, pushes, publication, Ponytail or SDK additions are included. The complete [migration map](../../architecture/repository-migration.md) and [progress record](../../reports/portable-sdk-progress.md) carry results and remaining limitations.

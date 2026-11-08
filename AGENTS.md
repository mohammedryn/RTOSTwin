# Project instructions

## Repository boundaries

- Current compatibility MCU code: `sdk/compat/v1/`; optional bridge: `host/bridge/`.
- Canonical v1 header: `protocol/v1/wire_format.h`; specification: `docs/protocol/v1.md`.
- Never compile archived/learning sources through recursive source globbing.
- Preserve user changes, untracked personal files and historical evidence bytes.
- Do not invoke, initialize, awaken or use Ponytail unless the user explicitly activates it by name.
- Never add Co-Authored-By trailers or assistant credits to commit messages.
- Do not commit, push or publish without user authorization.

## Graphify

- Read `graphify-out/GRAPH_REPORT.md` before architecture/codebase investigation when available.
- If `graphify-out/wiki/index.md` exists, navigate it first.
- Prefer `graphify query`, `graphify path` or `graphify explain` for module relationships; verify important relationships against current source because old graph entries can be stale.
- Run `graphify update .` after code migrations/changes. Keep archive, learning, personal files and generated output excluded by `.graphifyignore`.

## Verification

Run `python tools/run_legacy_tests.py`, `python -m pytest host/bridge/tests -q -p no:cacheprovider`, the `host-debug` configure/build/CTest presets and `python tools/check_repository.py`. Empty CTest selections are errors. Host mocks are not hardware proof. See `docs/reports/portable-sdk-progress.md` before beginning SDK additions.

## Commit and execution preference

- Use small, focused conventional commits such as feat(sdk), fix(uart), refactor(bridge), build or docs. Keep each behavior change and its regression tests together.
- Maintain commit_legder.md with commit references, intent, changes, engineering rationale/trade-offs, validation and primary references.
- Routine implementation choices are authorized for the current portable SDK plan; continue independent software work when hardware is unavailable and keep those gates explicit.

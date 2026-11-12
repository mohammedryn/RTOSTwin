# Local worktree and publication cleanup — 2026-11-13

The complete development branch remains `feat/portable-sdk`. Local `main` and
`release/clean-main` point to `81f21d879afa9eae2f653f18808ded83c322fc85`, a
new four-commit release history. The previous local `main` is preserved as
`backup/main-before-cleanup-20261113` at `4751a4977aecd7da34469f4287a8c605d85de573`.
The release history is independent of the development history. No push or remote
change was made.

All 22 sibling worktrees were audited and removed using `git worktree remove`.
Their branches were kept. Before removal, 12,645 changed, untracked or ignored
files were copied into per-worktree ZIP archives under
`.cleanup-preservation-2026-11-13/`; archived bytes were checked by SHA-256
against the originals, and the worktree HEAD and status were rechecked. The
archives include Git binary patches and NUL-delimited inventories. A complete
development-tree ZIP and an extracted `development-files/` copy of 563 files
excluded from the release are also retained there. Git's local `info/exclude`
prevents accidental staging of this preservation directory. The full development
branch and the user's existing untracked files remain in the main checkout.

The release contains 189 files: SDK, protocol, host tooling, hardware profiles
and templates, build support and reference firmware. It excludes documentation,
test directories, historical evidence and personal files. Root CMake was adapted
to build without the local tests; the release `.gitignore` only covers generated
output. The development version retains the original build/test setup. A history
scan found no `.md`, `.rst`, `.pdf`, `docs/`, `tests/` or `evidence/` paths in
objects reachable from the release tip. Of 187 release files compared with the
development checkout (excluding the two intentional build/ignore changes), 71
had only line-ending differences and the rest matched byte-for-byte.

Verification on 2026-11-13: 11/11 legacy C suites, 79/79 bridge tests, 59/59
host-debug CTest, and `tools/check_repository.py` passed in the development
checkout. The clean Git export configured and built the native SDK. Its CLI
validated the minimal example; a built wheel installed in an isolated virtual
environment and loaded both hardware profiles. The equivalent prepared candidate
also cross-built the F401 SPI example and MSPM0 capture peer with pinned vendor
dependencies. These are software/build results; physical testing remains open.

The live remote query on 2026-11-13 reported `main`,
`copilot/research-task-project-analysis`, and `vnv_final_release`. Remote `main`
was still `4751a4977aecd7da34469f4287a8c605d85de573` and includes existing
documentation/test paths. A future remote replacement or branch cleanup needs
explicit authorization and a separate assessment of all reachable remote refs;
the local history scan cannot erase content already online. The release tree has
no root project license file; do not invent one or imply that licensing has been
settled. No hardware validation or final release acceptance is claimed here.

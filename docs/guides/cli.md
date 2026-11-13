# SDK command-line tools

For an existing firmware application, start with the
[project integration guide](project-integration.md). `rtostwin` opens a local
terminal workspace when attached to a terminal; `scan` and `integrate` provide
guided or manual project integration. The standalone package workflow below
remains available.

Python 3.11+ is required. Package, file and stdin commands use the standard library.
Serial capture uses the optional pinned [capture extra](capture.md). Provision
the versions in `host/cli/tooling.lock.json` explicitly. An isolated installation
after provisioning can run without network access:

```text
python -m pip install --no-index --no-build-isolation --no-deps -e .
rtostwin --help
```

Start from `host/cli/examples/minimal.toml`. `project.source` names the RTOSTwin
SDK repository, not the application's firmware directory. Paths are relative to
the configuration file; spaces are supported. Compiler, CMake and Ninja may be
given as explicit paths or discovered on PATH. Normal commands never download
tools or dependencies.

```text
rtostwin validate --config rtostwin.toml --json
rtostwin doctor --config rtostwin.toml --json
rtostwin build --config rtostwin.toml --output "build/my SDK"
rtostwin inspect --artifact "build/my SDK/manifest.json"
```

`configure` creates a new TOML file without altering an existing project. Use
interactive prompts or a bounded JSON answer file:

```text
rtostwin configure --interactive --output rtostwin.toml
rtostwin configure --answers answers.json --output rtostwin.toml
```

A minimal offline answer file for the reviewed F401 can use:

```json
{
  "project_name": "my firmware",
  "source": "../RTOSTwin",
  "target_profile": "stm32f401re",
  "clock": "dwt",
  "frequency_hz": 84000000,
  "transport": "stm32f4_uart_dma",
  "sdk_profile": "minimal",
  "mode": "application"
}
```

The default ownership mode leaves clock, pins, vectors and callbacks with the
application. A scripted answer file can request the narrowly reviewed owned
initializers; it must grant every selected peripheral resource explicitly.
Existing output files require `--replace`, which publishes a complete validated
file by atomic replacement. Configuration is offline and does not edit firmware
sources.

`validate` checks the strict versioned TOML schema and semantic choices. Unknown
fields, invalid ranges, boolean integer values and incompatible CPU/FPU/ABI
selections fail. Available profiles are disabled, minimal, health, trace and
flight; see the [profile limits](profiles.md). An optional static worker requires
FreeRTOS and explicit `sdk.static_worker = 1`; application code starts it with
caller-owned task storage. Hardware choices are checked against the selected
narrow device catalog and explicit resource grants.

`capture` saves serial/file/stdin bytes and framing diagnostics to a new directory
without a metrics bridge. See [capture commands and output fields](capture.md).

`doctor` also checks actual provisioned compiler/build-tool versions and source
provenance. Explicit FreeRTOS builds require version11.1.0, the exact clean pinned
kernel checkout, actual port headers and an application-owned `FreeRTOSConfig.h`.
Attachment validates configuration; event hooks require explicit application
composition as described in the [FreeRTOS guide](freertos-integration.md).
Hardware accuracy, transport operation and timings remain
separate unavailable checks in the report.

`build` requires an empty output directory and invokes CMake/Ninja using argument
arrays. It installs matching headers/archive/CMake package files and writes
`manifest.json`, `inputs.json`, `NOTICE.txt` and `resource-report.json`. Failed
builds retain diagnostic outputs without a successful manifest. Use a fresh
directory when changing CPU/ABI/configuration. Application code and generated
peripheral ownership are not silently rewritten.

The manifest records normalized configuration, source/dependency digests, exact
compiler/tool identities, normalized compile flags and installed file hashes.
SDK identity excludes output paths, project labels and archive wall-clock
timestamps. It is distinct from the final firmware ELF build ID. Inspection
checks content/schema/header/archive consistency; it is not a release signature
or proof that a board runs. Flash/RAM/stack remain explicitly unmeasured without
the linked enabled/baseline firmware evidence required by the resource tools.

The project license has not been specified. Package notices preserve that status
and applicable upstream dependency notices rather than inventing a license.
Bridge dependencies and optional monitoring are separate from this CLI runtime.

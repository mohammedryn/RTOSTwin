# Host dependencies

The P0 baseline needs Python >=3.11, GCC or Clang, CMake >=3.24 and Ninja. No IDE or Arm cross compiler is needed for the eight native suites. CMake 3.31.6, Ninja Python package 1.11.1.4, Python 3.11.4 and MinGW GCC 6.3.0 were used locally; this host compiler is not a certification of an Arm toolchain.

For a fresh Windows environment, from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install cmake==3.31.6 ninja==1.11.1.4 pytest==8.2.2
python -m pip install -r host/bridge/requirements.txt
gcc --version
cmake --version
ninja --version
```

GCC must already be installed and on PATH. On Linux, use the corresponding compiler and virtual-environment activation (`. .venv/bin/activate`). The bridge requirements express minimum versions, not a complete dependency lock; the exact locally verified versions are recorded in [environment.json](../../evidence/portable-sdk/migration/environment.json).

During this cleanup CMake/Ninja were installed in `D:/rtostwin-tools/p0`, without replacing the user's Python environment. To use those existing local copies in PowerShell:

```powershell
$env:PATH = 'D:\rtostwin-tools\p0\cmake\data\bin;D:\rtostwin-tools\p0\bin;' + $env:PATH
```

Then run the root README commands. `CC` or `--cc` selects a compiler for the standalone runner. `CMAKE_C_COMPILER` selects it for CMake; set this when configuring a fresh build directory. No automatic downloads occur during native builds after dependency provisioning.

Docker Compose is optional and only needed to validate or run the metrics deployment. It was unavailable locally during initial inspection. Arm cross-builds, complete board firmware, a second vendor, RTT and SPI are later SDK/hardware gates; the P0 build does not substitute mocks for those results.

## Pinned firmware dependencies

[dependencies.lock.json](../../dependencies.lock.json) records exact source
commits and official Arm archive SHA-256 values. Provision dependencies outside
the repository or in an ignored local directory; normal builds never download
them. Verify the compiler archive hash before extracting/running it. Windows
13.3.Rel1 was verified and used locally; the Linux checksum is recorded from
Arm's release metadata, without claiming a Linux execution result.

The reference kernel is FreeRTOS11.1.0 (MIT), CMSIS-Core5.9.0 (Apache2.0),
STM32 deviceF4v2.6.10 (upstream per-file/Apache2.0 notices) and TI
MSPM0SDK2.05.00.05 (per-file BSD3Clause plus bundled third-party notices).
Retain upstream notices when redistributing their source or firmware containing
it. The compiler is provisioned tooling and is not bundled in the SDK package.

Example source provisioning, with `deps` an application-owned directory:

```text
git clone --depth 1 --branch V11.1.0 https://github.com/FreeRTOS/FreeRTOS-Kernel.git deps/FreeRTOS-Kernel
git clone --depth 1 --branch 5.9.0 https://github.com/ARM-software/CMSIS_5.git deps/CMSIS_5
git clone --depth 1 --branch v2.6.10 https://github.com/STMicroelectronics/cmsis-device-f4.git deps/cmsis-device-f4
git clone --depth 1 --branch mspm0_sdk_2_05_00_05 https://github.com/TexasInstruments/mspm0-sdk.git deps/mspm0-sdk
```

Check each `git rev-parse HEAD` against the lock's peeled commit; tags alone are
not the identity check. These are explicit provisioning commands. Afterward,
configure with dependency paths and `RTOSTWIN_TOOLCHAIN_BIN` pointing to the
extracted compiler's `bin` directory. The reference toolchain rejects a compiler
version other than GCC13.3.1 and unsupported CPU/FPU/ABI combinations. Use a fresh
build directory when changing architecture or toolchain selection.

For source-only core archives, configure the root project with `BUILD_TESTING=OFF`
and `cmake/toolchains/arm-none-eabi.cmake`; native tests use the host preset.
Seven core archives have compiled locally. Complete firmware linking and actual
board operation are distinct gates recorded in the progress report.

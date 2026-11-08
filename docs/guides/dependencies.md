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

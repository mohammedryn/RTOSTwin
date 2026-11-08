from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("settings,diagnostic", [
    (["RTOSTWIN_CPU=unknown"], "Unsupported RTOSTWIN_CPU"),
    (["RTOSTWIN_CPU=cortex-m0plus", "RTOSTWIN_FLOAT_ABI=hard", "RTOSTWIN_FPU=fpv4-sp-d16"],
     "Unreviewed CPU/FPU/float ABI combination"),
    (["RTOSTWIN_CPU=cortex-m4", "RTOSTWIN_FLOAT_ABI=soft", "RTOSTWIN_FPU=fpv4-sp-d16"],
     "Select an empty FPU"),
    (["RTOSTWIN_FLOAT_ABI=unknown"], "RTOSTWIN_FLOAT_ABI must be"),
])
def test_invalid_architecture_fails_before_compiler_discovery(tmp_path, settings, diagnostic):
    cmake = shutil.which("cmake")
    assert cmake, "The documented CMake dependency is required"
    result = subprocess.run(
        [cmake, "-S", str(ROOT), "-B", str(tmp_path / "build"), "-G", "Ninja",
         "-DCMAKE_TOOLCHAIN_FILE=" + str(ROOT / "cmake/toolchains/arm-none-eabi.cmake"),
         "-DBUILD_TESTING=OFF", *["-D" + value for value in settings]],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert diagnostic in result.stdout + result.stderr

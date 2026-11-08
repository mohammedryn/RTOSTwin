"""Required bindings fail at compile/link rather than silently succeeding."""
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def test_dwt_clock_requires_reviewed_capability(tmp_path):
    compiler = shutil.which("gcc")
    assert compiler, "The host test toolchain must provide GCC"
    result = subprocess.run(
        [compiler, "-std=c99", "-I", str(ROOT / "sdk/include"), "-I",
         str(ROOT / "tests/unit/fakes"), '-DRTOSTWIN_DEVICE_HEADER="dwt_device.h"',
         "-DRTOSTWIN_DWT_AVAILABLE=0", "-c", str(ROOT / "sdk/ports/cortex_m/clock_dwt.c"),
         "-o", str(tmp_path / "clock.o")], capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "explicitly reviewed cycle-counter capability" in result.stderr

def test_manual_port_requires_application_bindings(tmp_path):
    compiler = shutil.which("gcc")
    assert compiler, "The host test toolchain must provide GCC"
    result = subprocess.run(
        [compiler, "-std=c99", "-I", str(ROOT / "sdk/include"), "-c",
         str(ROOT / "sdk/ports/application/port.c"), "-o", str(tmp_path / "port.o")],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "Define RTOSTWIN_APPLICATION_HEADER" in result.stderr



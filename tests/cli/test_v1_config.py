"""A configured v1 emitter must not claim the reserved task-index nibble."""
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def test_v1_task_capacity_above_fifteen_is_a_compile_error(tmp_path):
    source = tmp_path / "capacity.c"
    source.write_text('#include "snapshot.h"\nint main(void) { return 0; }\n')
    compiler = shutil.which("gcc")
    assert compiler, "The documented native GCC dependency is required"
    result = subprocess.run(
        [compiler, "-std=c99", "-DRTOSTWIN_V1_MAX_TASKS=16", "-I", str(ROOT / "sdk/compat/v1/core"),
         "-c", str(source), "-o", str(tmp_path / "capacity.o")], capture_output=True, text=True,
    )
    assert result.returncode != 0, "A sixteenth delta slot collides with v1 system tags"
    assert "15" in result.stderr


def test_v1_capture_uses_the_configured_runtime_counter_type(tmp_path):
    compiler = shutil.which("gcc")
    assert compiler, "The documented native GCC dependency is required"
    result = subprocess.run(
        [compiler, "-std=c99", "-Wall", "-Wextra", "-Werror",
         "-DconfigRUN_TIME_COUNTER_TYPE=unsigned long", "-I", str(ROOT / "tests/legacy_c/mocks"),
         "-I", str(ROOT / "sdk/compat/v1/core"), "-c", str(ROOT / "sdk/compat/v1/core/snapshot.c"),
         "-o", str(tmp_path / "snapshot.o")], capture_output=True, text=True,
    )
    widths = subprocess.run([compiler, "-dM", "-E", "-x", "c", "-"], input="",
                            capture_output=True, text=True, check=True).stdout
    if "#define __SIZEOF_LONG__ 4" in widths:
        assert result.returncode == 0, result.stderr
    else:
        # LP64 hosts must reject a 64-bit counter explicitly; the v1 field is32bit.
        assert result.returncode != 0
        assert "runtime_counter_must_be_32_bits" in result.stderr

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

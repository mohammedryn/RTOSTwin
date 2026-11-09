from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("definition,diagnostic", [
    ("configUSE_TRACE_FACILITY=0", "requires configUSE_TRACE_FACILITY=1"),
    ("configNUMBER_OF_CORES=2", "single-core kernel"),
    ("tskKERNEL_VERSION_MAJOR=10", "reference FreeRTOS V11.1.0"),
    ("tskKERNEL_VERSION_MINOR=2", "reference FreeRTOS V11.1.0"),
])
def test_adapter_rejects_unreviewed_kernel_configuration(tmp_path, definition, diagnostic):
    compiler = shutil.which("gcc")
    assert compiler, "The host test toolchain must provide GCC"
    args = [compiler, "-std=c99", "-Wall", "-Wextra", "-Werror"]
    for directory in ("sdk/include", "sdk/src", "sdk/adapters/freertos/include", "tests/unit/fakes/freertos"):
        args += ["-I", str(ROOT / directory)]
    args += ["-D" + definition, "-c", str(ROOT / "sdk/adapters/freertos/src/adapter.c"),
             "-o", str(tmp_path / "adapter.o")]
    result = subprocess.run(args, capture_output=True, text=True)
    assert result.returncode != 0
    assert diagnostic in result.stderr

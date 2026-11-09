"""Actual pinned SEGGER source: host ring execution and Arm links, not hardware."""
import os
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
REVISION = '4d8feab3150f86f37a9d323ddc88d6cdf5673072'


def dependency():
    supplied = os.environ.get('SEGGER_RTT_PATH')
    if not supplied:
        pytest.skip('SEGGER_RTT_PATH with pinned official source required')
    path = Path(supplied).resolve()
    result = subprocess.run(['git', '-C', str(path), 'rev-parse', 'HEAD'],
                            capture_output=True, text=True)
    assert result.returncode == 0 and result.stdout.strip() == REVISION, result.stderr
    clean = subprocess.run(['git', '-C', str(path), 'diff', '--exit-code', 'HEAD', '--',
                            'RTT', 'Config', 'LICENSE.md'], capture_output=True, text=True)
    assert clean.returncode == 0, 'pinned RTT source has local modifications'
    return path


def run(command):
    result = subprocess.run([str(x) for x in command], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize('cpu', [None, 'cortex-m0', 'cortex-m0plus', 'cortex-m3',
                                 'cortex-m4', 'cortex-m7', 'cortex-m23', 'cortex-m33'])
def test_actual_segger_complete_copy_and_link(tmp_path, cpu):
    source = dependency()
    cmake = shutil.which('cmake')
    assert cmake, 'cmake is required'
    command = [cmake, '-S', ROOT / 'tests/integration/rtt', '-B', tmp_path,
               '-G', 'Ninja', f'-DRTOSTWIN_SOURCE_DIR={ROOT.as_posix()}',
               f'-DSEGGER_RTT_PATH={source.as_posix()}', '-DCMAKE_BUILD_TYPE=Debug']
    if cpu:
        compiler = os.environ.get('ARM_NONE_EABI_GCC')
        if not compiler:
            pytest.skip('pinned Arm compiler required for actual RTT cross-link')
        command += [f'-DCMAKE_C_COMPILER={Path(compiler).as_posix()}',
                    '-DCMAKE_SYSTEM_NAME=Generic', '-DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY',
                    f'-DRTOSTWIN_CPU={cpu}', '-DRTOSTWIN_FLOAT_ABI=soft',
                    f'-DCMAKE_C_FLAGS=-mcpu={cpu} -mthumb -mfloat-abi=soft']
    else:
        command += [f'-DCMAKE_C_COMPILER={shutil.which("gcc") or "gcc"}']
    run(command)
    run([cmake, '--build', tmp_path])
    if cpu is None:
        run([tmp_path / ('consumer.exe' if os.name == 'nt' else 'consumer')])

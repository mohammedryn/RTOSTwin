"""Check bounded private queue bookkeeping with the actual Arm ABI."""
import os
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_two_slot_queue_bookkeeping_fits_small_indices(tmp_path):
    compiler = os.environ.get('ARM_NONE_EABI_GCC')
    if not compiler or not Path(compiler).is_file():
        pytest.skip('Pinned Arm compiler is required')
    obj = tmp_path / 'transfer.o'
    subprocess.run([compiler, '-mcpu=cortex-m4', '-mthumb', '-std=c99',
                    '-I' + str(ROOT / 'sdk/include'), '-I' + str(ROOT / 'sdk/src'),
                    '-c', str(ROOT / 'sdk/src/core/transfer.c'), '-o', str(obj)], check=True)
    nm = Path(compiler).with_name('arm-none-eabi-nm.exe' if os.name == 'nt' else 'arm-none-eabi-nm')
    lines = subprocess.check_output([str(nm), '-S', str(obj)], text=True).splitlines()
    sizes = {parts[3]: int(parts[1], 16) for line in lines
             if len(parts := line.split()) == 4}
    assert sizes['s_slots'] <= 12
    assert sum(sizes[name] for name in ('s_owned', 's_building', 's_next')) <= 3
    assert sizes['rtostwin_frame_storage'] == 2 * 128


def test_loss_replay_cache_keeps_only_four_change_counters(tmp_path):
    compiler = os.environ.get('ARM_NONE_EABI_GCC')
    if not compiler or not Path(compiler).is_file():
        pytest.skip('Pinned Arm compiler is required')
    obj = tmp_path / 'metadata.o'
    subprocess.run([compiler, '-mcpu=cortex-m4', '-mthumb', '-std=c99',
                    '-I' + str(ROOT / 'sdk/include'), '-I' + str(ROOT / 'sdk/src'),
                    '-c', str(ROOT / 'sdk/src/protocol/metadata.c'), '-o', str(obj)], check=True)
    nm = Path(compiler).with_name('arm-none-eabi-nm.exe' if os.name == 'nt' else 'arm-none-eabi-nm')
    lines = subprocess.check_output([str(nm), '-S', str(obj)], text=True).splitlines()
    sizes = {parts[3]: int(parts[1], 16) for line in lines
             if len(parts := line.split()) == 4}
    assert sizes['s_loss_previous'] == 4 * 4

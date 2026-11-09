import os
from pathlib import Path
import subprocess
import pytest

ROOT = Path(__file__).resolve().parents[2]

@pytest.mark.parametrize('cpu', ['cortex-m0plus', 'cortex-m4'])
def test_emergency_entry_preserves_exception_state_before_switch(tmp_path, cpu):
    cc = os.environ.get('ARM_NONE_EABI_GCC')
    if not cc:
        pytest.skip('pinned Arm compiler unavailable')
    obj = tmp_path / 'entry.o'
    subprocess.run([cc, '-mcpu='+cpu, '-mthumb', '-c', str(ROOT/'sdk/ports/cortex_m/panic_entry.S'), '-o', str(obj)], check=True)
    dump = Path(cc).with_name('arm-none-eabi-objdump.exe')
    text = subprocess.check_output([str(dump), '-dr', str(obj)], text=True).lower()
    msp, psp, switch = text.index('mrs\tr0, msp'), text.index('mrs\tr1, psp'), text.index('msr\tmsp, r3')
    assert msp < switch and psp < switch
    assert text.index('mov\tr2, lr') < switch
    assert 'rtostwin_panic_exception_dispatch' in text
    assert '\tbl\t' not in text

@pytest.mark.parametrize('board,cpu', [('stm32f401re','cortex-m4'), ('ti_mspm0g3507','cortex-m0plus')])
def test_linker_reserves_panic_outside_startup_ranges(tmp_path, board, cpu):
    cc = os.environ.get('ARM_NONE_EABI_GCC')
    if not cc:
        pytest.skip('pinned Arm compiler unavailable')
    source = tmp_path/'fixture.S'
    source.write_text('.syntax unified\n.thumb\n.global Reset_Handler\n.thumb_func\nReset_Handler: b .\n.section .noinit.rtostwin_panic,"aw",%nobits\n.balign 4\n.space 256\n.section .noinit.rtostwin_history,"aw",%nobits\n.balign 4\n.space 204\n')
    elf = tmp_path/'fixture.elf'
    subprocess.run([cc, '-mcpu='+cpu, '-mthumb', '-nostdlib', '-Wl,-T,'+str(ROOT/'examples'/board/'firmware.ld'), str(source), '-o', str(elf)], check=True)
    readelf = Path(cc).with_name('arm-none-eabi-readelf.exe')
    sections = subprocess.check_output([str(readelf), '-SW', str(elf)], text=True)
    symbols = subprocess.check_output([str(readelf), '-sW', str(elf)], text=True)
    assert '.rtostwin_panic' in sections and 'NOBITS' in next(line for line in sections.splitlines() if '.rtostwin_panic' in line)
    def sym(name):
        return int(next(line.split()[1] for line in symbols.splitlines() if line.split()[-1:] == [name]),16)
    start, end = sym('__rtostwin_panic_start'), sym('__rtostwin_panic_end')
    assert end-start == 256 and start % 4 == 0
    bss_end = sym('_ebss' if board == 'stm32f401re' else '__bss_end__')
    assert start >= bss_end
    hstart, hend = sym('__rtostwin_history_start'), sym('__rtostwin_history_end')
    assert hstart >= end and hend-hstart == 204 and hstart % 4 == 0
    assert 'NOBITS' in next(line for line in sections.splitlines() if '.rtostwin_history' in line)

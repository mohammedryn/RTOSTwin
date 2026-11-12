"""Reference images must boot with the real build-ID linker option enabled."""
import os
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(('board', 'cpu', 'section', 'origin'), [
    ('stm32f401re', 'cortex-m4', '.isr_vector', 0x08000000),
    ('ti_mspm0g3507', 'cortex-m0plus', '.intvecs', 0),
])
def test_build_id_never_precedes_boot_vectors(tmp_path, board, cpu, section, origin):
    compiler = os.environ.get('ARM_NONE_EABI_GCC')
    if not compiler or not Path(compiler).is_file():
        pytest.skip('ARM_NONE_EABI_GCC is required')
    objdump = str(Path(compiler).with_name('arm-none-eabi-objdump.exe' if os.name == 'nt' else 'arm-none-eabi-objdump'))
    source = tmp_path / 'vectors.c'
    source.write_text(f'void Reset_Handler(void) {{ for (;;) {{}} }}\n'
                      f'__attribute__((section("{section}"),used)) '
                      'const unsigned int vectors[] = {0x20001000, 0x12345679};\n')
    elf = tmp_path / 'firmware.elf'
    subprocess.run([compiler, '-mcpu=' + cpu, '-mthumb', '-nostdlib',
                    '-Wl,--build-id=sha1', '-T' + str(ROOT / 'examples' / board / 'firmware.ld'),
                    str(source), '-o', str(elf)], check=True)
    lines = subprocess.check_output([objdump, '-h', str(elf)], text=True).splitlines()
    row = next(line.split() for line in lines if len(line.split()) > 3 and line.split()[1] == section)
    assert int(row[3], 16) == origin
    assert any('.note.gnu.build-id' in line for line in lines)

"""Owned initialization is generated only for exact reviewed resources."""
from dataclasses import replace
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'host/cli/src'))


def owned_config(sections, cpu, tmp_path):
    from rtostwin_cli.config import ProjectConfig
    from rtostwin_cli.hardware import resolve_hardware
    sections['hardware']['mode'] = 'owned'
    partial = ProjectConfig(path=tmp_path / 'project.toml', name='owned', source=ROOT, cpu=cpu, **sections)
    sections['hardware']['grants'] = list(resolve_hardware(partial).required_resources)
    return replace(partial, hardware=sections['hardware'])


@pytest.mark.parametrize('name', ['stm32f401re', 'ti_mspm0g3507'])
def test_owned_generation_emits_only_exact_reviewed_device_initializer(name, tmp_path):
    from rtostwin_cli.generate import generate_bindings
    from test_hardware_schema import reference_sections, ti_reference_sections
    sections = reference_sections() if name == 'stm32f401re' else ti_reference_sections()
    cpu = 'cortex-m4' if name == 'stm32f401re' else 'cortex-m0plus'
    config = owned_config(sections, cpu, tmp_path)
    out = tmp_path / name
    manifest = generate_bindings(config, out).data
    source = (out / 'rtostwin_owned_init.c').read_text(encoding='utf-8')
    assert 'rtostwin_generated_owned_init' in source
    assert 'SystemClock_Config' not in source and 'SysTick_Handler' not in source
    assert 'TIM' in source if name == 'ti_mspm0g3507' else 'USART2_IRQHandler' not in source
    assert 'rtostwin_owned_init.c' in manifest['outputs']
    assert set(manifest['template_hashes']) == {
        'hardware.h.tmpl', 'hardware.c.tmpl',
        'owned_init.c.tmpl', 'owned_init.h.tmpl'
    }


def test_owned_generation_rejects_incomplete_or_extra_grants_without_writes(tmp_path):
    from rtostwin_cli.generate import generate_bindings, GenerationError
    from dataclasses import replace
    from test_hardware_schema import reference_sections
    from test_owned_generation import owned_config
    config = owned_config(reference_sections(), 'cortex-m4', tmp_path)
    for grants in (config.hardware['grants'][:-1], config.hardware['grants'] + ['irq:SysTick']):
        selected = dict(config.hardware, grants=grants)
        out = tmp_path / ('bad-' + str(len(grants)))
        with pytest.raises(GenerationError):
            generate_bindings(replace(config, hardware=selected), out)
        assert not out.exists()


def test_owned_generation_refuses_custom_hardware(tmp_path):
    from rtostwin_cli.generate import generate_bindings, GenerationError
    from test_hardware_schema import reference_sections
    from rtostwin_cli.config import ProjectConfig
    sections = reference_sections()
    sections['target'].update(profile='custom', device='custom', package='custom')
    sections['hardware']['mode'] = 'owned'
    config = ProjectConfig(path=tmp_path/'custom.toml', name='custom', source=ROOT,
                           cpu='cortex-m4', **sections)
    with pytest.raises(GenerationError):
        generate_bindings(config, tmp_path/'out')
    assert not (tmp_path/'out').exists()


def test_owned_initializers_compile_against_pinned_vendor_device_headers(tmp_path):
    import os
    import subprocess
    arm = Path(os.environ.get('ARM_NONE_EABI_GCC', ''))
    cmsis = Path('D:/rtostwin-tools/CMSIS_5-5.9.0/CMSIS/Core/Include')
    st = Path('D:/rtostwin-tools/cmsis-device-f4-2.6.10/Include')
    ti = Path('D:/rtostwin-tools/mspm0-sdk-2.05.00.05/source')
    if not arm.is_file() or not cmsis.is_dir() or not st.is_dir() or not ti.is_dir():
        pytest.skip('pinned Arm toolchain and vendor SDK headers unavailable')
    from rtostwin_cli.generate import generate_bindings
    from test_hardware_schema import reference_sections, ti_reference_sections
    cases = (
        ('m4', 'cortex-m4', reference_sections(), ['-DSTM32F401xE', '-I', str(st)]),
        ('m0plus', 'cortex-m0plus', ti_reference_sections(), ['-D__MSPM0G3507__', '-I', str(ti)]),
    )
    for name, cpu, sections, vendor_flags in cases:
        config = owned_config(sections, cpu, tmp_path)
        out = tmp_path / name
        generate_bindings(config, out)
        command = [str(arm), '-mcpu=' + cpu, '-mthumb', '-std=c99', '-Wall', '-Wextra', '-Werror',
                   '-I', str(ROOT/'sdk/include'), '-I', str(out), '-I', str(cmsis), *vendor_flags,
                   '-c', str(out/'rtostwin_owned_init.c'), '-o', str(out/'owned-init.o')]
        result = subprocess.run(command, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr

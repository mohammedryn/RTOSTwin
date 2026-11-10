"""Strict optional schema extension; hardware facts come from narrow profiles."""
from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'host/cli/src'))
from rtostwin_cli.hardware import HardwareError, parse_hardware_sections, resolve_hardware


def reference_sections():
    return {
        'target': {'version': 1, 'profile': 'stm32f401re', 'profile_version': 1,
                   'device': 'STM32F401RE', 'package': 'LQFP64'},
        'recorder': {'version': 1, 'frequency_hz': 84000000, 'resolution_ticks': 1,
                     'runs_in_sleep': False, 'guard_frequency_hz': 1000, 'max_guard_gap': 1000},
        'hardware': {'version': 1, 'mode': 'application', 'callbacks': {'lock': 'app_lock', 'unlock': 'app_unlock'},
                     'clock': {'kind': 'dwt', 'backend_version': 1,
                               'dwt': {'input_hz': 84000000, 'guard_callback': 'app_guard'}},
                     'transport': {'kind': 'stm32f4_uart_dma', 'backend_version': 1,
                                   'stm32f4_uart_dma': {'instance': 'USART2', 'tx_pin': 'PA2',
                                       'tx_function': 'USART2_TX', 'alternate_function': 7,
                                       'input_hz': 42000000, 'baud': 921600, 'word_bits': 8,
                                       'parity': 'none', 'stop_bits': 1, 'dma_controller': 'DMA1',
                                       'dma_stream': 6, 'dma_channel': 4, 'dma_memory': 'SRAM', 'irq_priority': 6}},
                     'reservations': [], 'grants': []}}


def ti_reference_sections():
    data = reference_sections()
    data['target'].update(profile='ti_mspm0g3507', device='MSPM0G3507')
    data['recorder']['frequency_hz'] = 4000000
    data['hardware']['clock'] = {'kind': 'timer32', 'backend_version': 1, 'timer32': {
        'instance': 'TIMG12', 'input_hz': 32000000, 'divider': 8, 'prescaler': 0,
        'width': 32, 'counter_callback': 'read_timg12', 'guard_callback': 'app_guard'}}
    data['hardware']['transport'] = {'kind': 'application', 'backend_version': 1,
                                     'application': {'tx_callback': 'my_tx'}}
    return data


def test_reference_profile_has_separate_static_asserted_and_unavailable_coverage():
    model = resolve_hardware(reference_sections())
    assert model.profile['device'] == 'STM32F401RE'
    assert 'pin:PA2' in model.required_resources
    statuses = {c.status for c in model.checks}
    assert {'proven', 'user_asserted', 'unavailable'} <= statuses


def test_application_ownership_is_default_and_inputs_are_not_mutated():
    data = reference_sections(); del data['hardware']['mode']
    assert resolve_hardware(data).definition.hardware['mode'] == 'application'
    assert 'mode' not in data['hardware']


def test_custom_profile_retains_unreviewed_device_label_without_claiming_support():
    data = reference_sections()
    data['target'].update(profile='custom', device='MY_CORTEX_M_CHIP', package='unreviewed')
    data['hardware']['clock'] = {'kind': 'application', 'backend_version': 1, 'application': {'time_callback': 'clock_now'}}
    data['hardware']['transport'] = {'kind': 'application', 'backend_version': 1, 'application': {'tx_callback': 'tx_submit'}}
    assert resolve_hardware(data).profile is None


@pytest.mark.parametrize('path,value', [
    (('target', 'version'), True), (('target', 'profile_version'), 2),
    (('target', 'package'), 'BGA'), (('target', 'device'), 'STM32F411RE'),
    (('hardware', 'transport', 'backend_version'), 99),
    (('hardware', 'transport', 'stm32f4_uart_dma', 'tx_pin'), 'PA3'),
    (('hardware', 'transport', 'stm32f4_uart_dma', 'instance'), 'USART6'),
    (('hardware', 'transport', 'stm32f4_uart_dma', 'dma_stream'), 5),
    (('hardware', 'transport', 'stm32f4_uart_dma', 'dma_channel'), 1),
    (('hardware', 'transport', 'stm32f4_uart_dma', 'unknown'), 1),
    (('hardware', 'callbacks', 'lock'), 'bad();'),
    (('recorder', 'frequency_hz'), 4000000),
    (('recorder', 'runs_in_sleep'), 0), (('recorder', 'max_guard_gap'), 60000),
])
def test_bad_fields_have_field_level_diagnostics(path, value):
    data = reference_sections(); selected = data
    for part in path[:-1]: selected = selected[part]
    selected[path[-1]] = value
    with pytest.raises(HardwareError) as error:
        resolve_hardware(data)
    assert path[-1] in str(error.value)


def test_incomplete_and_stale_backend_sections_are_rejected():
    assert parse_hardware_sections({}) is None
    with pytest.raises(HardwareError, match='target.*recorder.*hardware'):
        parse_hardware_sections({'target': {}})
    data = reference_sections()
    data['hardware']['clock']['timer32'] = {}
    with pytest.raises(HardwareError, match='timer32'):
        resolve_hardware(data)


def test_custom_target_never_infers_peripherals_from_cpu():
    data = reference_sections()
    data['target'].update(profile='custom', device='custom', package='custom')
    data['hardware']['clock'] = {'kind': 'application', 'backend_version': 1,
                                 'application': {'time_callback': 'my_time'}}
    data['hardware']['transport'] = {'kind': 'application', 'backend_version': 1,
                                     'application': {'tx_callback': 'my_tx'}}
    model = resolve_hardware(data)
    assert model.profile is None and not model.required_resources
    assert not any(c.status == 'proven' and 'pin' in c.field for c in model.checks)
    data['hardware']['mode'] = 'owned'
    with pytest.raises(HardwareError, match='mode'):
        resolve_hardware(data)


def test_mspm0_has_no_dwt_and_no_guessed_physical_transport():
    data = reference_sections()
    data['target'].update(profile='ti_mspm0g3507', device='MSPM0G3507')
    with pytest.raises(HardwareError, match='dwt'):
        resolve_hardware(data)
    data = ti_reference_sections()
    assert 'timer:TIMG12' in resolve_hardware(data).required_resources
    data['hardware']['clock']['timer32']['width'] = 16
    with pytest.raises(HardwareError, match='width'):
        resolve_hardware(data)


def test_user_install_catalog_lookup_in_isolated_user_base(tmp_path):
    import os
    import shutil
    import subprocess
    import sysconfig
    root = Path(__file__).resolve().parents[2]
    userbase = tmp_path / 'userbase'
    env = os.environ.copy()
    env['PYTHONUSERBASE'] = str(userbase)
    env.pop('PYTHONPATH', None)
    probe = subprocess.run([sys.executable, '-c', 'import site; print(site.getusersitepackages())'],
                           env=env, cwd=tmp_path, text=True, capture_output=True, check=True)
    usersite = Path(probe.stdout.strip())
    shutil.copytree(root/'host/cli/src/rtostwin_cli', usersite/'rtostwin_cli')
    shutil.copytree(root/'hardware', userbase/'share/rtostwin/hardware')
    result = subprocess.run([sys.executable, '-c', 'from rtostwin_cli.hardware import load_profile; print(load_profile("stm32f401re")["id"])'],
                            env=env, cwd=tmp_path, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == 'stm32f401re'

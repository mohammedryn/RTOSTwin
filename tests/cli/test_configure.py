"""Fresh guided project configuration without changing existing files."""
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'host/cli/src'))


def answers(path, **overrides):
    values = {
        'project_name': 'Twin demo 🚀',
        'source': str(ROOT),
        'target_profile': 'stm32f401re',
        'clock': 'dwt',
        'frequency_hz': 84_000_000,
        'transport': 'stm32f4_uart_dma',
        'mode': 'application',
        'sdk_profile': 'minimal',
        'callbacks': {'lock': 'app_lock', 'unlock': 'app_unlock', 'guard': 'app_guard'},
    }
    values.update(overrides)
    from rtostwin_cli.configure import ConfigureAnswers
    return ConfigureAnswers(path=path, values=values)


def test_configure_toml_roundtrip_uses_existing_strict_parser(tmp_path):
    from rtostwin_cli.config import load_config
    from rtostwin_cli.configure import configure_project, configuration_toml
    path = tmp_path / 'project with spaces.toml'
    config = configure_project(answers(path))
    path.write_text(configuration_toml(config), encoding='utf-8', newline='\n')
    loaded = load_config(path)
    assert loaded.config_digest == config.config_digest
    assert loaded.name == 'Twin demo 🚀'
    assert loaded.source == ROOT
    assert loaded.hardware['transport']['kind'] == 'stm32f4_uart_dma'


def test_transport_switch_creates_fresh_backend_without_stale_uart_fields(tmp_path):
    from rtostwin_cli.configure import configure_project
    selected = answers(tmp_path / 'project.toml', transport='application_uplink',
                       callbacks={'lock': 'app_lock', 'unlock': 'app_unlock', 'guard': 'app_guard',
                                  'submit': 'app_submit', 'context': 'app_transport'}, completion_mode='deferred')
    config = configure_project(selected)
    assert config.hardware['transport']['kind'] == 'application_uplink'
    assert 'stm32f4_uart_dma' not in config.hardware['transport']
    assert config.hardware['transport']['application_uplink']['completion_mode'] == 'deferred'


def test_custom_profile_requires_application_clock_and_transport(tmp_path):
    from rtostwin_cli.configure import configure_project
    custom = answers(tmp_path / 'custom.toml', target_profile='custom', custom_device='My MCU',
                     custom_package='QFN48', cpu='cortex-m33', clock='application',
                     transport='application', callbacks={'lock': 'app_lock', 'unlock': 'app_unlock',
                                                         'time': 'app_now', 'tx': 'app_tx'},
                     frequency_hz=48_000_000)
    config = configure_project(custom)
    assert config.target['device'] == 'My MCU'
    assert config.cpu == 'cortex-m33'
    assert config.hardware['clock']['kind'] == 'application'


def test_invalid_answers_fail_before_output_creation(tmp_path):
    from rtostwin_cli.configure import ConfigureError, configure_project
    invalid = answers(tmp_path / 'bad.toml', target_profile='ti_mspm0g3507', transport='stm32f4_uart_dma')
    with pytest.raises(ConfigureError):
        configure_project(invalid)
    assert not invalid.path.exists()


def test_noninteractive_answers_reject_duplicate_json_keys_and_nonfinite_values(tmp_path):
    from rtostwin_cli.configure import read_answers_json, ConfigureError
    duplicate = tmp_path / 'duplicate.json'
    duplicate.write_text('{"project_name":"a","project_name":"b"}')
    with pytest.raises(ConfigureError, match='duplicate'):
        read_answers_json(duplicate)
    duplicate.write_text('{"project_name":NaN}')
    with pytest.raises(ConfigureError, match='non-finite'):
        read_answers_json(duplicate)


def test_configure_cli_answers_writes_new_file_and_refuses_replace_by_default(tmp_path, capsys):
    from rtostwin_cli.cli import main
    answer_file = tmp_path / 'answers.json'
    answer_file.write_text(json.dumps(answers(tmp_path / 'ignored.toml').values), encoding='utf-8')
    output = tmp_path / 'configured.toml'
    args = ['configure', '--answers', str(answer_file), '--output', str(output)]
    assert main(args) == 0
    original = output.read_bytes()
    assert 'Twin demo' in original.decode('utf-8')
    assert main(args) == 1
    assert output.read_bytes() == original
    assert 'configured' in capsys.readouterr().out


def test_configure_replace_is_explicit_and_roundtrips(tmp_path):
    from rtostwin_cli.cli import main
    from rtostwin_cli.config import load_config
    answer_file = tmp_path / 'answers.json'
    answer_file.write_text(json.dumps(answers(tmp_path / 'ignored.toml').values), encoding='utf-8')
    out = tmp_path / 'replace.toml'
    out.write_text('keep existing\n')
    assert main(['configure', '--answers', str(answer_file), '--output', str(out)]) == 1
    before = out.read_text(encoding='utf-8')
    assert before == 'keep existing\n'
    assert main(['configure', '--answers', str(answer_file), '--output', str(out), '--replace']) == 0
    loaded = load_config(out)
    assert loaded.name == 'Twin demo 🚀'
    assert 'schema_version' in out.read_text(encoding='utf-8')


def test_interactive_configuration_resolves_defaults_without_touching_firmware(tmp_path):
    from rtostwin_cli.configure import collect_interactive_answers, configure_project
    responses = iter(['Interactive demo', str(ROOT), 'stm32f401re', 'application', 'minimal',
                      'soft', 'dwt', '', '', '', '', '', 'stm32f4_uart_dma', '', ''])
    selected = collect_interactive_answers(tmp_path/'interactive.toml', input_fn=lambda _prompt: next(responses),
                                           output_fn=lambda _message: None)
    config = configure_project(selected)
    assert config.hardware['clock']['kind'] == 'dwt'
    assert config.hardware['transport']['kind'] == 'stm32f4_uart_dma'
    assert config.source == ROOT
    assert not selected.path.exists()

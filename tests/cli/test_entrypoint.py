from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'host/cli/src'))

def test_unsupported_commands_do_not_report_success(capsys):
    from rtostwin_cli.cli import main
    with pytest.raises(SystemExit) as caught:
        main(['unsupported-command'])
    assert caught.value.code == 2
    assert 'invalid choice' in capsys.readouterr().err


def test_validate_json_and_invalid_config_exit(tmp_path, capsys):
    from rtostwin_cli.cli import main
    from test_config import write_config
    assert main(['validate', '--config', str(write_config(tmp_path)), '--json']) == 0
    assert 'unavailable_hardware_checks' in capsys.readouterr().out
    assert main(['validate', '--config', str(write_config(tmp_path, sdk='abi_version=5')), '--json']) == 1



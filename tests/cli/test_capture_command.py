import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'host/cli/src'))
from rtostwin_cli.cli import main


def test_cli_file_capture_preserves_binary_input(tmp_path, capsys):
    raw = b'\x00\x1a\xff\xaa\x55legacy'
    source = tmp_path / 'source.bin'
    source.write_bytes(raw)
    output = tmp_path / 'saved'
    assert main(['capture', '--file', str(source), '--output', str(output), '--validation', 'raw']) == 0
    result = json.loads(capsys.readouterr().out)
    assert result['bytes_captured'] == len(raw) and result['stop_reason'] == 'eof'
    assert (output / 'raw.bin').read_bytes() == raw
    assert Path(result['report']).is_file()


def test_invalid_limit_precedes_source_and_output_creation(tmp_path, capsys):
    output = tmp_path / 'absent'
    assert main(['capture', '--port', 'COM_DO_NOT_OPEN', '--output', str(output), '--duration', 'nan']) == 1
    assert not output.exists()
    assert 'finite' in capsys.readouterr().err


def test_baud_is_not_silently_ignored_for_file(tmp_path, capsys):
    source = tmp_path / 'source.bin'
    source.write_bytes(b'input')
    output = tmp_path / 'absent'
    assert main(['capture', '--file', str(source), '--output', str(output), '--baud', '9600']) == 1
    assert not output.exists() and 'serial' in capsys.readouterr().err


def environment():
    values = os.environ.copy()
    values['PYTHONPATH'] = str(ROOT / 'host/cli/src') + os.pathsep + values.get('PYTHONPATH', '')
    values['PYTHONDONTWRITEBYTECODE'] = '1'
    return values


def test_cli_binary_stdin_pipe(tmp_path):
    raw = b'\x00\x1a\r\n\xff' * 30
    output = tmp_path / 'stdin'
    command = [sys.executable, '-m', 'rtostwin_cli.cli', 'capture', '--stdin', '--output', str(output), '--validation', 'raw']
    result = subprocess.run(command, input=raw, capture_output=True, env=environment(), timeout=5)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)['bytes_captured'] == len(raw)
    assert (output / 'raw.bin').read_bytes() == raw


def test_cli_idle_stdin_pipe_has_a_finite_capture_duration(tmp_path):
    output = tmp_path / 'idle'
    command = [sys.executable, '-m', 'rtostwin_cli.cli', 'capture', '--stdin', '--output', str(output), '--duration', '.03']
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environment())
    try:
        process.wait(timeout=5)  # Keep the writer open and idle until the command exits.
        assert process.returncode == 0, process.stderr.read()
        result = json.loads(process.stdout.read())
        assert result['stop_reason'] == 'duration' and result['bytes_captured'] == 0
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
        process.stdin.close()
        process.stdout.close()
        process.stderr.close()


def test_cli_local_serial_loopback_is_not_a_hardware_claim(tmp_path, capsys):
    pytest.importorskip('serial')
    output = tmp_path / 'loop'
    assert main(['capture', '--port', 'loop://', '--output', str(output), '--duration', '.01']) == 0
    report = json.loads((output / 'capture.json').read_text())
    assert report['source']['kind'] == 'serial-loopback'
    assert report['bytes_captured'] == report['decoded_frames'] == 0


@pytest.mark.parametrize('arguments', [
    ['--file', 'input.bin'],
    ['--file', 'input.bin', '--stdin', '--output', 'unused'],
    ['--port', 'COM1', '--output', 'unused', '--baud', 'nope'],
    ['--file', 'input.bin', '--output', 'unused', '--validation', 'invalid'],
])
def test_capture_usage_errors_exit_two(arguments, tmp_path):
    result = subprocess.run(
        [sys.executable, '-m', 'rtostwin_cli.cli', 'capture', *arguments],
        cwd=tmp_path, capture_output=True, env=environment(), timeout=5)
    assert result.returncode == 2
    assert b'usage:' in result.stderr and b'error:' in result.stderr
    assert not (tmp_path / 'unused').exists()


def test_capture_help_exits_zero(tmp_path):
    result = subprocess.run(
        [sys.executable, '-m', 'rtostwin_cli.cli', 'capture', '--help'],
        cwd=tmp_path, capture_output=True, env=environment(), timeout=5)
    assert result.returncode == 0
    assert b'usage:' in result.stdout and b'--validation' in result.stdout
    assert not result.stderr


@pytest.mark.parametrize('failure', ['semantic', 'source', 'output'])
def test_capture_failures_exit_one(failure, tmp_path):
    source = tmp_path / 'input.bin'
    source.write_bytes(b'data')
    output = tmp_path / 'output'
    arguments = ['--file', str(source), '--output', str(output)]
    if failure == 'semantic':
        arguments += ['--duration', 'nan']
    elif failure == 'source':
        source.unlink()
    else:
        output.mkdir()
    result = subprocess.run(
        [sys.executable, '-m', 'rtostwin_cli.cli', 'capture', *arguments],
        cwd=tmp_path, capture_output=True, env=environment(), timeout=5)
    assert result.returncode == 1
    assert b'rtostwin:' in result.stderr
    if failure == 'semantic':
        assert not output.exists()

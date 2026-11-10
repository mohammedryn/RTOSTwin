import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'host/cli/src'))
from rtostwin_cli.cli import main
from analysis_fixtures import golden_bytes


def test_analysis_commands_decode_report_export_and_preserve_files(tmp_path, capsys):
    raw = tmp_path/'raw.bin'; original = golden_bytes(); raw.write_bytes(original)
    assert main(['decode', '--input', str(raw)]) == 0
    assert len(json.loads(capsys.readouterr().out)['events']) == 4
    assert main(['report', '--input', str(raw)]) == 0
    assert 'SHA-256' in capsys.readouterr().out
    output = tmp_path/'trace.json'
    assert main(['perfetto', '--input', str(raw), '--output', str(output)]) == 0
    assert len([v for v in json.loads(output.read_text())['traceEvents'] if v['ph'] == 'i']) == 4
    saved = output.read_bytes()
    assert main(['decode', '--input', str(raw), '--output', str(output)]) == 1
    assert output.read_bytes() == saved and raw.read_bytes() == original
    assert main(['report', '--input', str(tmp_path/'absent')]) == 1


def test_analysis_limits_fail_without_partial_output(tmp_path, capsys):
    raw = tmp_path/'raw.bin'; raw.write_bytes(golden_bytes())
    output = tmp_path/'report.txt'
    assert main(['report', '--input', str(raw), '--max-events', '3', '--output', str(output)]) == 1
    assert not output.exists()
    assert 'event limit' in capsys.readouterr().err

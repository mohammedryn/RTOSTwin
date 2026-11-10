"""Native deterministic models are protocol demonstrations, never board timing proof."""
import json
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'host/cli/src'))
from rtostwin_cli.decode import decode_capture


def test_native_diagnostic_cases_emit_real_sdk_bytes_and_separate_truth(tmp_path):
    output = tmp_path/'case evidence'
    result = subprocess.run([sys.executable, str(ROOT/'examples/diagnostic_cases/run_models.py'),
                             '--output', str(output), '--compiler', shutil.which('gcc') or 'gcc'],
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    recipe = json.loads((output/'recipe.json').read_text())
    for header in ('sdk/src/flight/flight.h', 'sdk/src/health/health.h'):
        assert recipe['inputs'][header] == hashlib.sha256((ROOT/header).read_bytes()).hexdigest()
    for scenario in ('contention', 'interrupt_storm'):
        before = json.loads((output/f'{scenario}-before/evidence.json').read_text())
        after = json.loads((output/f'{scenario}-after/evidence.json').read_text())
        assert before['model']['deadline_missed'] is True
        assert after['model']['deadline_missed'] is False
        assert before['physical_measurement'] is False
        for variant in ('before', 'after'):
            case = output/f'{scenario}-{variant}'
            capture = decode_capture(case)
            assert capture.events and capture.sequence_gaps == capture.record_gaps == 0
            assert not capture.diagnostics
            assert capture.sessions[0]['build']['firmware_id'] == before['application_firmware_id']
            evidence = json.loads((case/'evidence.json').read_text())['model']
            completion = next(e for e in capture.events if e.id == 0x8003)
            assert (completion.timestamp, completion.arg0, completion.arg1) == (
                evidence['finished_ticks'], evidence['finished_ticks'], evidence['deadline_ticks'])
            assert sum(e.id == 0x2000 for e in capture.events) == evidence['interrupt_count']
            assert (case/'report.txt').is_file() and (case/'trace.json').is_file()
    repeated = subprocess.run([sys.executable, str(ROOT/'examples/diagnostic_cases/run_models.py'),
                               '--output', str(output)], capture_output=True, text=True, timeout=30)
    assert repeated.returncode == 1

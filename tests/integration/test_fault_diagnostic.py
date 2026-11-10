"""Actual C retention/read/chunk bytes, with modeled entry and rebinding only."""
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'host/cli/src'))
from rtostwin_cli.decode import decode_capture
from rtostwin_cli.wire import decode_stream


def test_fault_model_recovers_only_matching_body_and_exports_atomic_chunks(tmp_path):
    output = tmp_path/'fault evidence'
    result = subprocess.run([sys.executable, str(ROOT/'examples/diagnostic_cases/run_fault_model.py'),
                             '--output', str(output), '--compiler', shutil.which('gcc') or 'gcc'],
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    evidence = json.loads((output/'evidence.json').read_text())
    assert evidence['physical_reset'] is False
    model = evidence['model']
    assert model['mismatched_read_rejected'] and model['rejected_output_unchanged']
    assert model['history_count'] == 1 and model['clear_rejected_read']
    capture = decode_capture(output/'raw.bin')
    assert not capture.diagnostics and len(capture.panics) == 1
    panic = capture.panics[0]
    assert panic.registers['PC'] == model['pc'] == 0x08001235
    assert panic.registers['LR'] == model['lr'] == 0x08001001
    assert panic.reason == 42 and panic.timestamp is None
    assert panic.captured_session_id == 0x4641554c and panic.session_id == 0x5245434f
    body = bytes.fromhex(panic.raw_hex)
    assert struct.unpack_from('<H', body, 136)[0] == 1
    frames = list(decode_stream([output.joinpath('raw.bin').read_bytes()]))
    assert len([f for f in frames if f.type == 7]) == 3
    damaged = tmp_path/'truncated.bin'
    # Remove the last complete chunk rather than accidentally changing its CRC.
    raw = output.joinpath('raw.bin').read_bytes()
    last_length = len(frames[-1].payload) + 26
    damaged.write_bytes(raw[:-last_length])
    incomplete = decode_capture(damaged)
    assert not incomplete.panics and incomplete.incomplete_transactions == 1
    assert (output/'report.txt').is_file()

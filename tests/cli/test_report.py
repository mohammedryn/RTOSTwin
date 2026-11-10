from pathlib import Path
import sys
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'host/cli/src'))
from rtostwin_cli.decode import decode_capture
from rtostwin_cli.report import render_report, write_new_output
from analysis_fixtures import panic_bytes, panic_stream


def test_report_has_raw_fault_addresses_and_honest_unknowns(tmp_path):
    source = tmp_path/'raw.bin'; source.write_bytes(panic_stream(panic_bytes()))
    capture = decode_capture(source)
    text = render_report(capture)
    assert '0x08001235' in text and '0x08001001' in text
    assert 'not_requested' in text and 'SHA-256' in text
    assert 'unknown' in text.lower() and 'offline' in text.lower()
    assert text == render_report(capture)


def test_report_output_never_replaces_user_file(tmp_path):
    output = tmp_path/'report.txt'; output.write_text('user content')
    with pytest.raises(FileExistsError):
        write_new_output(output, 'new')
    assert output.read_text() == 'user content'
    fresh = tmp_path/'new report.txt'; write_new_output(fresh, 'complete\n')
    assert fresh.read_text() == 'complete\n'

def test_report_shows_failed_bundle_claims(tmp_path):
    import json
    (tmp_path/'raw.bin').write_bytes(panic_stream(panic_bytes()))
    (tmp_path/'capture.json').write_text(json.dumps({'completed': False, 'stop_reason': 'source_error',
        'validation_complete': False, 'source_errors': [{'phase': 'read', 'message': 'serial disconnected'}]}))
    text = render_report(decode_capture(tmp_path))
    assert 'source_error' in text and 'serial disconnected' in text
    assert 'validation_complete' in text and 'unverified' in text.lower()

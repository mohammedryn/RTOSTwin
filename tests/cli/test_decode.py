import hashlib
import json
from pathlib import Path
import sys
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'host/cli/src'))
from rtostwin_cli.decode import CaptureDecodeError, CaptureDecodeLimits, decode_capture
from analysis_fixtures import frame, golden_bytes, panic_bytes, panic_stream, VECTORS
from test_symbols import actual_arm_elf


def test_decode_frozen_capture_preserves_raw_counts_and_unknowns(tmp_path):
    raw = golden_bytes(); source = tmp_path/'raw.bin'; source.write_bytes(raw)
    result = decode_capture(source)
    assert result.raw_sha256 == hashlib.sha256(raw).hexdigest()
    assert result.bytes_read == len(raw) and result.frame_count == 10
    assert len(result.events) == 4 and len(result.panics) == 1
    assert result.panics[0].registers == {}  # Unsupported fields never become zero-valued evidence.
    assert result.panics[0].symbol_status == 'not_requested'
    assert source.read_bytes() == raw
    assert result.losses and result.triggers


def test_missing_elf_keeps_actual_raw_addresses(tmp_path):
    source = tmp_path/'raw.bin'; source.write_bytes(panic_stream(panic_bytes()))
    result = decode_capture(source, tmp_path/'missing.elf')
    panic = result.panics[0]
    assert panic.registers['PC'] == 0x08001235 and panic.registers['LR'] == 0x08001001
    assert panic.symbol_status == 'unavailable' and not panic.symbols


def test_panic_symbols_require_actual_matching_application_elf(actual_arm_elf, tmp_path):
    from rtostwin_cli.symbols import load_symbols
    elf, identity, tools = actual_arm_elf
    table = load_symbols(elf, identity, toolchain_bin=tools)
    function = next(f for f in table.functions if f.name == 'fault_site')
    raw = tmp_path/'raw.bin'; raw.write_bytes(panic_stream(panic_bytes(identity, pc=function.start | 1)))
    matched = decode_capture(raw, elf, toolchain_bin=tools).panics[0]
    assert matched.symbols['PC']['function'] == 'fault_site'
    raw.write_bytes(panic_stream(panic_bytes(bytes(reversed(identity)), pc=function.start | 1)))
    mismatched = decode_capture(raw, elf, toolchain_bin=tools).panics[0]
    assert mismatched.symbol_status == 'mismatch' and not mismatched.symbols
    assert mismatched.registers['PC'] == function.start | 1


def test_corruption_gap_and_partial_panic_remain_visible(tmp_path):
    frames = [bytes.fromhex(v['hex']) for v in VECTORS[:10]]
    corrupted = bytearray(frames[3]); corrupted[-1] ^= 1
    source = tmp_path/'raw.bin'
    source.write_bytes(b''.join(frames[:3]) + corrupted + b''.join(frames[4:9]))
    result = decode_capture(source)
    assert result.diagnostics['crc'] == 1 and result.sequence_gaps >= 1
    assert not result.panics and result.incomplete_transactions >= 1


def test_bundle_and_limits_are_explicit(tmp_path):
    raw = golden_bytes(); (tmp_path/'raw.bin').write_bytes(raw)
    assert decode_capture(tmp_path).raw_sha256 == hashlib.sha256(raw).hexdigest()
    with pytest.raises(CaptureDecodeError):
        decode_capture(tmp_path, limits=CaptureDecodeLimits(max_bytes=len(raw)-1))
    with pytest.raises(CaptureDecodeError):
        decode_capture(tmp_path, limits=CaptureDecodeLimits(max_events=3))


def test_decode_is_deterministic_and_retains_unknown_late_join(tmp_path):
    source = tmp_path/'late.bin'; source.write_bytes(bytes.fromhex(VECTORS[3]['hex']))
    first = decode_capture(source); second = decode_capture(source)
    assert first.to_dict() == second.to_dict()
    assert len(first.events) == 4 and all(e.frequency_hz is None for e in first.events)


def test_lost_map_and_event_gap_cannot_authorize_object_names(tmp_path):
    source = tmp_path/'lost map.bin'
    # SESSION and BUILD arrive; the map frame is lost before EVENTS.
    source.write_bytes(b''.join(bytes.fromhex(v['hex']) for v in (VECTORS[0], VECTORS[1], VECTORS[3])))
    decoded = decode_capture(source)
    assert decoded.sequence_gaps == 1
    assert len(decoded.events) == 4 and all(e.object_name == 'unknown' for e in decoded.events)
    assert not decoded.sessions[0]['metadata_current']


def test_partial_metadata_abandoned_by_frame_gap_is_counted(tmp_path):
    import struct
    body = bytes.fromhex(VECTORS[1]['payload_hex'])[16:]
    partial = struct.pack('<HBBIHHI', 1, 1, 0, 1, 0, 2, len(body)) + body[:30]
    source = tmp_path/'partial.bin'
    source.write_bytes(bytes.fromhex(VECTORS[0]['hex']) + frame(2, partial, 1) +
                       frame(3, bytes.fromhex(VECTORS[3]['payload_hex']), 3,
                             stamp=int.from_bytes(bytes.fromhex(VECTORS[3]['hex'])[16:24], 'little')))
    decoded = decode_capture(source)
    assert decoded.sequence_gaps == 1 and decoded.incomplete_transactions == 1


def test_capture_bundle_hash_and_incomplete_status_are_reported(tmp_path):
    (tmp_path/'raw.bin').write_bytes(golden_bytes())
    (tmp_path/'capture.json').write_text(json.dumps({'raw_sha256': 'wrong', 'completed': False}))
    decoded = decode_capture(tmp_path)
    assert decoded.diagnostics['capture_hash_mismatch'] == 1
    assert decoded.diagnostics['capture_incomplete'] == 1
    (tmp_path/'capture.json').write_bytes(b'x'*131073)
    assert decode_capture(tmp_path).diagnostics['capture_metadata_invalid'] == 1


def test_application_values_do_not_become_object_names(tmp_path):
    import struct
    baseline = b''.join(bytes.fromhex(v['hex']) for v in VECTORS[:3])
    payload = struct.pack('<HHQIHHII', 1, 1, 100, 1, 0x8000, 0, 1, 0)
    raw = tmp_path/'app.bin'; raw.write_bytes(baseline + frame(3, payload, 3, stamp=100))
    assert decode_capture(raw).events[0].object_name == 'unknown'

def test_failed_bundle_preserves_claimed_source_provenance(tmp_path):
    (tmp_path/'raw.bin').write_bytes(golden_bytes())
    metadata = {'completed': False, 'stop_reason': 'source_error', 'validation_complete': False,
                'source_errors': [{'kind': 'source', 'phase': 'read', 'message': 'serial disconnected', 'read_bytes': 12}]}
    (tmp_path/'capture.json').write_text(json.dumps(metadata))
    decoded = decode_capture(tmp_path)
    assert decoded.capture_provenance == metadata
    assert decoded.to_dict()['capture_provenance'] == metadata

def test_invalid_or_oversized_provenance_is_not_trusted(tmp_path):
    (tmp_path/'raw.bin').write_bytes(golden_bytes())
    metadata = {'completed': False, 'source_errors': [{'message': 'x' * 1025}]}
    (tmp_path/'capture.json').write_text(json.dumps(metadata))
    decoded = decode_capture(tmp_path)
    assert decoded.capture_provenance == {}
    assert decoded.diagnostics['capture_metadata_invalid'] == 1

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'host/cli/src'))
from rtostwin_cli.wire import DecodeLimits, decode_stream
from rtostwin_cli.state import SessionState, apply_frame

VECTORS = json.loads((Path(__file__).resolve().parents[2] / 'protocol/v2/fixtures/golden.json').read_text())['vectors']


def test_baseline_replay_and_reconnect():
    state = SessionState(clock=lambda: 0.0)
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:3]]
    for frame in frames:
        assert apply_frame(state, frame).accepted
    assert state.baseline_current
    for frame in frames:
        assert apply_frame(state, frame).accepted
    assert state.baseline_current
    state.reconnect()
    assert not state.baseline_current


def test_fixture_stream_accepts_all_seven_types():
    state = SessionState(clock=lambda: 0.0)
    for vector in VECTORS:
        if vector['accepted']:
            frame = next(iter(decode_stream([bytes.fromhex(vector['hex'])], DecodeLimits())))
            assert apply_frame(state, frame).accepted, vector['name']


def test_partial_map_is_atomic_and_timeout_invalidates():
    import struct
    from rtostwin_cli.wire import DecodedFrame
    now = [0.0]
    state = SessionState(clock=lambda: now[0])
    for vector in VECTORS[:3]:
        assert apply_frame(state, next(iter(decode_stream([bytes.fromhex(vector['hex'])], DecodeLimits())))).accepted
    original = state.objects.copy()
    body = b'\x00\x00'
    prefix = struct.pack('<HBBIHHI', 1, 2, 0, 9, 0, 2, len(body))
    assert apply_frame(state, DecodedFrame(2, state.session_id, 3, 0, prefix + body[:1])).accepted
    assert state.objects == original
    now[0] = 2.0
    assert state.advance_time() == 1
    assert state.objects == original and state.errors['timeout'] == 1


def test_late_join_replay_reconnect_and_missing_startup():
    state = SessionState(clock=lambda: 1.0)
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:3]]
    for frame in frames[1:]: apply_frame(state, frame)
    assert not state.baseline_current
    for frame in frames: apply_frame(state, frame)
    assert state.baseline_current
    state.reconnect()
    for frame in frames: apply_frame(state, frame)
    assert state.baseline_current


def test_reordered_chunks_and_completed_transaction_conflict():
    import struct
    from rtostwin_cli.wire import DecodedFrame
    state = SessionState(clock=lambda: 0.0)
    body = b'\x00\x00'
    def chunk(seq, index, byte):
        return DecodedFrame(2, 5, seq, 0, struct.pack('<HBBIHHI', 1, 2, 0, 8, index, 2, 2) + byte)
    assert apply_frame(state, chunk(0, 1, body[1:])).accepted
    assert state.objects is None
    assert apply_frame(state, chunk(1, 0, body[:1])).accepted
    assert state.objects == {}
    assert apply_frame(state, chunk(2, 0, body[:1])).accepted
    assert not apply_frame(state, chunk(3, 0, b'\x01')).accepted
    assert state.objects == {}


def test_frame_sequence_wrap_and_gap_diagnostic():
    from dataclasses import replace
    frame = next(iter(decode_stream([bytes.fromhex(VECTORS[0]['hex'])], DecodeLimits())))
    state = SessionState()
    apply_frame(state, replace(frame, sequence=0xffffffff))
    apply_frame(state, replace(frame, sequence=0))
    assert state.sequence_gaps == 0
    apply_frame(state, replace(frame, sequence=2))
    assert state.sequence_gaps == 1 and not state.intervals_current


def test_stale_transaction_and_late_completion_cannot_replace_new_map():
    import struct
    from rtostwin_cli.wire import DecodedFrame
    state = SessionState(clock=lambda: 0.0)
    def chunk(seq, tx, index, count, bodylen, data):
        return DecodedFrame(2, 5, seq, 0, struct.pack('<HBBIHHI', 1, 2, 0, tx, index, count, bodylen) + data)
    assert apply_frame(state, chunk(0, 1, 0, 2, 2, b'\0')).accepted
    assert apply_frame(state, chunk(1, 2, 0, 1, 2, b'\0\0')).accepted
    assert not apply_frame(state, chunk(2, 1, 1, 2, 2, b'\0')).accepted
    assert not apply_frame(state, chunk(3, 1, 0, 2, 2, b'\0')).accepted
    assert state.objects == {}


def test_loss_clears_health_cpu_and_unknown_objects_are_labeled():
    state = SessionState()
    assert state.object_label(123) == 'unknown'
    state.health = {'cpu': 0.5}
    state.intervals_current = True
    from rtostwin_cli.wire import DecodedFrame
    assert not apply_frame(state, DecodedFrame(issue='crc')).accepted
    assert state.health is None and not state.intervals_current


def test_session_rechecks_build_received_before_capabilities():
    from dataclasses import replace
    build = next(iter(decode_stream([bytes.fromhex(VECTORS[1]['hex'])], DecodeLimits())))
    session = next(iter(decode_stream([bytes.fromhex(VECTORS[0]['hex'])], DecodeLimits())))
    state = SessionState()
    assert apply_frame(state, build).accepted
    payload = bytearray(session.payload)
    payload[3] &= ~3
    result = apply_frame(state, replace(session, sequence=2, payload=bytes(payload)))
    assert not result.accepted and state.build is None

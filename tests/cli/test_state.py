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
    assert not result.accepted and state.build is not None and state.session is None


def test_intervals_recover_after_baseline_and_loss_with_fresh_events():
    from dataclasses import replace
    state = SessionState(clock=lambda: 0.0)
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:4]]
    for frame in frames: assert apply_frame(state, frame).accepted
    assert state.intervals_current
    from rtostwin_cli.wire import DecodedFrame
    apply_frame(state, DecodedFrame(issue='crc'))
    assert not state.intervals_current
    # A damaged frame could have been SESSION; replay context first.
    assert apply_frame(state, replace(frames[3], sequence=4)).accepted
    assert not state.intervals_current
    assert apply_frame(state, replace(frames[0], sequence=5)).accepted
    assert apply_frame(state, replace(frames[3], sequence=6)).accepted
    assert state.intervals_current


def test_injected_baseline_replay_recovers_within_two_seconds():
    now = [0.25]
    state = SessionState(clock=lambda: now[0])
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:3]]
    # Join after startup; complete replays occur at integer seconds.
    assert not state.baseline_current
    now[0] = 1.0
    for frame in frames: assert apply_frame(state, frame).accepted
    assert state.baseline_current and now[0] - 0.25 <= 2.0
    state.reconnect(); now[0] = 1.5
    now[0] = 2.0
    for frame in frames: assert apply_frame(state, frame).accepted
    assert state.baseline_current and now[0] - 1.5 <= 2.0


def test_health_cpu_recovers_after_fresh_anchor_and_epoch_clears_it():
    from dataclasses import replace
    import struct
    state = SessionState(clock=lambda: 0.0)
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:5]]
    for frame in frames: assert apply_frame(state, frame).accepted
    assert state.intervals_current and state.health['cpu'] is None
    health = frames[4]
    payload = bytearray(health.payload)
    struct.pack_into('<I', payload, 4, 2)
    assert apply_frame(state, replace(health, sequence=5, payload=bytes(payload))).accepted
    assert state.health['cpu'] is not None
    session = frames[0]; payload = bytearray(session.payload)
    struct.pack_into('<I', payload, 4, 4)
    assert apply_frame(state, replace(session, sequence=6, payload=bytes(payload))).accepted
    assert not state.intervals_current and state.health is None


def test_changed_build_stays_incompatible_after_both_replays():
    from dataclasses import replace
    import struct
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:3]]
    state = SessionState(clock=lambda: 0.0)
    for frame in frames: assert apply_frame(state, frame).accepted
    original = state.build.copy()
    payload = bytearray(frames[1].payload)
    struct.pack_into('<I', payload, 4, 2)
    payload[16] ^= 0x80
    changed = replace(frames[1], sequence=3, payload=bytes(payload))
    assert not apply_frame(state, changed).accepted
    assert not state.baseline_current and state.build == original
    assert not apply_frame(state, replace(changed, sequence=4)).accepted
    assert apply_frame(state, replace(frames[1], sequence=5)).accepted
    assert not state.baseline_current and state.build == original
    state.reconnect()
    for frame in frames: assert apply_frame(state, frame).accepted
    assert state.baseline_current


def test_rejected_session_preserves_accepted_session_and_build():
    from dataclasses import replace
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:3]]
    state = SessionState(clock=lambda: 0.0)
    for frame in frames: assert apply_frame(state, frame).accepted
    old_session, old_build = state.session.copy(), state.build.copy()
    payload = bytearray(frames[0].payload)
    payload[3] &= ~3
    assert not apply_frame(state, replace(frames[0], sequence=3, payload=bytes(payload))).accepted
    assert state.session == old_session and state.build == old_build
    assert state.clock_valid and state.baseline_current


def test_same_epoch_clock_loss_and_frequency_change_clear_intervals():
    from dataclasses import replace
    import struct
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:4]]
    for mode in ('lost', 'frequency'):
        state = SessionState(clock=lambda: 0.0)
        for frame in frames: assert apply_frame(state, frame).accepted
        assert state.intervals_current
        state.health = {'cpu': 0.5}
        payload = bytearray(frames[0].payload)
        if mode == 'lost':
            cap, = struct.unpack_from('<H', payload, 2)
            struct.pack_into('<H', payload, 2, cap & ~0x400)
            struct.pack_into('<II', payload, 8, 0, 0)
        else:
            struct.pack_into('<I', payload, 8, 500000)
        assert apply_frame(state, replace(frames[0], sequence=4, payload=bytes(payload))).accepted
        assert not state.intervals_current and state.health is None


def test_unknown_or_incompatible_event_objects_do_not_form_intervals():
    import struct
    from dataclasses import replace
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:4]]
    # Golden map has task id 1, generation 2; exercise task and resource references.
    for ident, a, b in [(0x1000, 99, 2), (0x1000, 1, 3), (0x3000, 1, 1), (0x3010, 99, 1)]:
        state = SessionState(clock=lambda: 0.0)
        for frame in frames[:3]: assert apply_frame(state, frame).accepted
        events = [(100, 0, ident, 0, a, b), (101, 1, ident, 0, a, b)]
        payload = struct.pack('<HH', 2, 1) + b''.join(struct.pack('<QIHHII', *event) for event in events)
        assert apply_frame(state, replace(frames[3], timestamp=100, payload=payload)).accepted
        assert not state.intervals_current
        assert state.events == tuple(events)


def test_valid_task_object_reference_allows_interval_recovery():
    import struct
    from dataclasses import replace
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:4]]
    state = SessionState(clock=lambda: 0.0)
    for frame in frames[:3]: assert apply_frame(state, frame).accepted
    events = [(100, 0, 0x1000, 0, 1, 2), (101, 1, 0x1000, 0, 1, 2)]
    payload = struct.pack('<HH', 2, 1) + b''.join(struct.pack('<QIHHII', *event) for event in events)
    assert apply_frame(state, replace(frames[3], timestamp=100, payload=payload)).accepted
    assert state.intervals_current


def test_missing_session_distrusts_clock_until_a_session_replays():
    from dataclasses import replace
    from rtostwin_cli.wire import DecodedFrame
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:4]]
    for disruption in ('gap', 'crc'):
        state = SessionState(clock=lambda: 0.0)
        for frame in frames: assert apply_frame(state, frame).accepted
        if disruption == 'crc':
            assert not apply_frame(state, DecodedFrame(issue='crc')).accepted
            seq = 4
        else:
            seq = 5
        assert apply_frame(state, replace(frames[3], sequence=seq)).accepted
        assert not state.intervals_current
        assert apply_frame(state, replace(frames[3], sequence=seq+1)).accepted
        assert not state.intervals_current
        assert apply_frame(state, replace(frames[0], sequence=seq+2)).accepted
        assert apply_frame(state, replace(frames[3], sequence=seq+3)).accepted
        assert state.intervals_current


def test_replayed_context_does_not_reuse_an_untrusted_event_anchor():
    import struct
    from dataclasses import replace
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:4]]
    state = SessionState(clock=lambda: 0.0)
    for frame in frames: assert apply_frame(state, frame).accepted
    def event(seq, record, stamp):
        payload=struct.pack('<HHQIHHII', 1, 1, stamp, record, 0x8001, 0, 0, 0)
        return replace(frames[3], sequence=seq, timestamp=stamp, payload=payload)
    assert apply_frame(state, event(5, 10, 100)).accepted
    assert apply_frame(state, replace(frames[0], sequence=6)).accepted
    assert apply_frame(state, event(7, 11, 101)).accepted
    assert not state.intervals_current
    assert apply_frame(state, event(8, 12, 102)).accepted
    assert state.intervals_current


def test_health_only_cpu_recovers_after_context_replay_without_events():
    from dataclasses import replace
    import struct
    from rtostwin_cli.wire import DecodedFrame
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:5]]
    state = SessionState(clock=lambda: 0.0)
    for frame in frames[:3]: assert apply_frame(state, frame).accepted
    def health(seq, tx):
        payload = bytearray(frames[4].payload)
        struct.pack_into('<I', payload, 4, tx)
        return replace(frames[4], sequence=seq, payload=bytes(payload))
    assert apply_frame(state, health(3, 1)).accepted
    assert state.health['cpu'] is None
    assert apply_frame(state, health(4, 2)).accepted
    assert state.health['cpu'] is not None and not state.intervals_current
    assert not apply_frame(state, DecodedFrame(issue='crc')).accepted
    assert apply_frame(state, health(5, 3)).accepted
    assert state.health is None
    assert apply_frame(state, replace(frames[0], sequence=6)).accepted
    assert apply_frame(state, health(7, 4)).accepted
    assert state.health is None
    assert apply_frame(state, replace(frames[1], sequence=8)).accepted
    assert apply_frame(state, replace(frames[2], sequence=9)).accepted
    assert apply_frame(state, health(10, 5)).accepted
    assert state.health['cpu'] is None
    assert apply_frame(state, health(11, 6)).accepted
    assert state.health['cpu'] is not None


def test_health_wrong_task_generation_does_not_restore_old_metrics():
    from dataclasses import replace
    import struct
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:5]]
    state = SessionState(clock=lambda: 0.0)
    for frame in frames[:3]: assert apply_frame(state, frame).accepted
    def health(seq, tx, generation):
        payload = bytearray(frames[4].payload)
        struct.pack_into('<I', payload, 4, tx)
        struct.pack_into('<I', payload, 44, generation)
        return replace(frames[4], sequence=seq, payload=bytes(payload))
    assert apply_frame(state, health(3, 1, 2)).accepted
    assert apply_frame(state, health(4, 2, 3)).accepted
    assert state.health is None
    assert apply_frame(state, health(5, 3, 2)).accepted
    assert state.health['cpu'] is None
    assert apply_frame(state, health(6, 4, 2)).accepted
    assert state.health['cpu'] is not None


def test_health_received_without_reannounced_context_cannot_restore_heap():
    from dataclasses import replace
    from rtostwin_cli.wire import DecodedFrame
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:5]]
    state = SessionState(clock=lambda: 0.0)
    for frame in frames[:3]: assert apply_frame(state, frame).accepted
    assert not apply_frame(state, DecodedFrame(issue='crc')).accepted
    assert apply_frame(state, replace(frames[4], sequence=3)).accepted
    assert state.health is None


def test_health_recovery_requires_full_context_replay_after_gap_and_crc():
    from dataclasses import replace
    import struct
    from rtostwin_cli.wire import DecodedFrame
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:5]]
    for failure in ('crc', 'gap'):
        state = SessionState(clock=lambda: 0.0)
        for frame in frames[:3]: assert apply_frame(state, frame).accepted
        def health(seq, tx):
            payload = bytearray(frames[4].payload)
            struct.pack_into('<I', payload, 4, tx)
            return replace(frames[4], sequence=seq, payload=bytes(payload))
        assert apply_frame(state, health(3, 1)).accepted
        assert apply_frame(state, health(4, 2)).accepted
        assert state.health['cpu'] is not None
        if failure == 'crc':
            assert not apply_frame(state, DecodedFrame(issue='crc')).accepted
            seq = 5
        else:  # The missing frame may have been a changed map.
            seq = 6
        assert apply_frame(state, replace(frames[0], sequence=seq)).accepted
        assert apply_frame(state, health(seq+1, 3)).accepted
        assert apply_frame(state, health(seq+2, 4)).accepted
        assert state.health is None
        # Identical BUILD replay alone is still insufficient.
        assert apply_frame(state, replace(frames[1], sequence=seq+3)).accepted
        assert apply_frame(state, health(seq+4, 5)).accepted
        assert state.health is None
        assert apply_frame(state, replace(frames[2], sequence=seq+5)).accepted
        assert apply_frame(state, health(seq+6, 6)).accepted
        assert state.health['cpu'] is None
        assert apply_frame(state, health(seq+7, 7)).accepted
        assert state.health['cpu'] is not None


def test_health_context_replay_requires_every_identical_build_chunk():
    from dataclasses import replace
    from rtostwin_cli.wire import DecodedFrame
    import struct
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:5]]
    state = SessionState(clock=lambda: 0.0)
    data = frames[1].payload[16:]
    def build(seq, index):
        chunk = data[:30] if index == 0 else data[30:]
        return replace(frames[1], sequence=seq, payload=struct.pack('<HBBIHHI',1,1,0,1,index,2,len(data))+chunk)
    def health(seq, tx):
        payload=bytearray(frames[4].payload); struct.pack_into('<I',payload,4,tx)
        return replace(frames[4], sequence=seq, payload=bytes(payload))
    for frame in (frames[0], build(1,0), build(2,1), replace(frames[2],sequence=3)):
        assert apply_frame(state,frame).accepted
    assert not apply_frame(state,DecodedFrame(issue='crc')).accepted
    for frame in (replace(frames[0],sequence=4), build(5,0), replace(frames[2],sequence=6),health(7,1),health(8,2)):
        assert apply_frame(state,frame).accepted
    assert state.health is None
    for frame in (build(9,1),health(10,3),health(11,4)):
        assert apply_frame(state,frame).accepted
    assert state.health['cpu'] is not None


def test_lost_changed_map_cannot_restore_old_task_health():
    from dataclasses import replace
    import struct
    frames = [next(iter(decode_stream([bytes.fromhex(v['hex'])], DecodeLimits()))) for v in VECTORS[:5]]
    state=SessionState(clock=lambda:0.0)
    for frame in frames[:3]: assert apply_frame(state,frame).accepted
    def health(seq,tx,generation):
        payload=bytearray(frames[4].payload); struct.pack_into('<I',payload,4,tx); struct.pack_into('<I',payload,44,generation)
        return replace(frames[4],sequence=seq,payload=bytes(payload))
    assert apply_frame(state,replace(frames[0],sequence=4)).accepted # lost changed MAP sequence 3
    for frame in (health(5,1,2),health(6,2,2),replace(frames[1],sequence=7)):
        assert apply_frame(state,frame).accepted
    assert state.health is None
    changed=bytearray(frames[2].payload); struct.pack_into('<I',changed,4,2); struct.pack_into('<I',changed,22,3)
    assert apply_frame(state,replace(frames[2],sequence=8,payload=bytes(changed))).accepted
    assert apply_frame(state,health(9,3,2)).accepted and state.health is None
    assert apply_frame(state,replace(frames[1],sequence=10)).accepted
    assert apply_frame(state,health(11,4,3)).accepted and state.health['cpu'] is None
    assert apply_frame(state,health(12,5,3)).accepted and state.health['cpu'] is not None


def test_clock_epoch_change_requires_fresh_health_metadata():
    from dataclasses import replace
    import struct
    frames=[next(iter(decode_stream([bytes.fromhex(v['hex'])],DecodeLimits()))) for v in VECTORS[:5]]
    state=SessionState(clock=lambda:0.0)
    for frame in frames[:3]: assert apply_frame(state,frame).accepted
    payload=bytearray(frames[0].payload); struct.pack_into('<I',payload,4,4)
    assert apply_frame(state,replace(frames[0],sequence=3,payload=bytes(payload))).accepted
    def health(seq,tx):
        body=bytearray(frames[4].payload); struct.pack_into('<I',body,4,tx)
        return replace(frames[4],sequence=seq,payload=bytes(body))
    assert apply_frame(state,health(4,1)).accepted and state.health is None
    assert apply_frame(state,replace(frames[1],sequence=5)).accepted
    assert apply_frame(state,replace(frames[2],sequence=6)).accepted
    assert apply_frame(state,health(7,2)).accepted and state.health['cpu'] is None
    assert apply_frame(state,health(8,3)).accepted and state.health['cpu'] is not None


def test_loss_requires_session_before_health_context_replay():
    from dataclasses import replace
    import struct
    frames=[next(iter(decode_stream([bytes.fromhex(v['hex'])],DecodeLimits()))) for v in VECTORS[:6]]
    state=SessionState(clock=lambda:0.0)
    for frame in frames[:3]: assert apply_frame(state,frame).accepted
    assert apply_frame(state,replace(frames[5],sequence=3)).accepted
    assert apply_frame(state,replace(frames[1],sequence=4)).accepted
    assert apply_frame(state,replace(frames[2],sequence=5)).accepted
    health=bytearray(frames[4].payload); struct.pack_into('<I',health,4,1)
    assert apply_frame(state,replace(frames[4],sequence=6,payload=bytes(health))).accepted
    assert state.health is None
    for seq,frame in enumerate(frames[:3],start=7): assert apply_frame(state,replace(frame,sequence=seq)).accepted
    struct.pack_into('<I',health,4,2)
    assert apply_frame(state,replace(frames[4],sequence=10,payload=bytes(health))).accepted
    assert state.health['cpu'] is None
    struct.pack_into('<I',health,4,3)
    assert apply_frame(state,replace(frames[4],sequence=11,payload=bytes(health))).accepted
    assert state.health['cpu'] is not None

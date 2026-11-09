"""Frozen schema-2 event vectors and schema-1 rejection."""
import json
import struct
from pathlib import Path
from rtostwin_cli.wire import decode_stream, validate_payload, DecodeLimits

ROOT = Path(__file__).resolve().parents[2]

def test_schema2_literal_blocked_ready_and_schema1_rejection():
    fixture = json.loads((ROOT / 'protocol/v2/fixtures/schema2-golden.json').read_text())['vectors'][0]
    decoded = list(decode_stream([bytes.fromhex(fixture['hex'])]))
    assert len(decoded) == 1 and decoded[0].issue is None
    assert decoded[0].payload.hex() == fixture['payload_hex']
    schema1 = bytearray(decoded[0].payload)
    struct.pack_into('<H', schema1, 2, 1)
    assert not validate_payload(3, schema1, 10, DecodeLimits())


def test_schema2_events_reject_conflicting_build():
    from rtostwin_cli.state import SessionState, apply_frame
    fixture = json.loads((ROOT / 'protocol/v2/fixtures/schema2-golden.json').read_text())['vectors'][0]
    frame = list(decode_stream([bytes.fromhex(fixture['hex'])]))[0]
    state = SessionState(session_id=frame.session_id, build={'record_schema': 1})
    result = apply_frame(state, frame)
    assert not result.accepted and result.issue == 'record_schema_mismatch'
    assert state.events == ()


def test_supported_schedule_intervals_and_loss():
    from rtostwin_cli.schedule import ScheduleReconstruction
    schedule = ScheduleReconstruction()
    def event(t, seq, ident, a, b): return (t, seq, ident, 0, a, b)
    for record in [event(10,0,0x1000,7,2), event(20,1,0x1003,7,2),
                   event(30,2,0x1004,7,2), event(35,3,0x1000,7,2),
                   event(40,4,0x2000,5,1), event(42,5,0x2000,6,2),
                   event(44,6,0x2001,6,2), event(45,7,0x2001,5,1),
                   event(50,8,0x1003,7,2)]:
        schedule.apply(record)
    assert schedule.intervals == [('run',7,10,20), ('blocked',7,20,30),
        ('ready',7,30,35), ('run',7,35,40), ('irq',5,40,42),
        ('irq',6,42,44), ('irq',5,44,45), ('run',7,45,50)]
    schedule.invalidate()
    schedule.apply(event(60,9,0x1004,7,2))
    assert ('blocked',7,50,60) not in schedule.intervals
    assert schedule.unknown


def test_ready_from_isr_preserves_irq_and_running_state():
    from rtostwin_cli.schedule import ScheduleReconstruction
    s = ScheduleReconstruction()
    for event in [(1,0,0x1000,0,1,1), (2,1,0x1003,0,1,1),
                  (3,2,0x1000,0,2,2), (4,3,0x2000,1,5,1),
                  (5,4,0x1004,1,1,1), (6,5,0x2001,1,5,1),
                  (7,6,0x1000,0,1,1)]: s.apply(event)
    assert ('blocked',1,2,5) in s.intervals
    assert ('irq',5,4,6) in s.intervals
    assert ('run',2,6,7) in s.intervals

def test_unnamed_objects_display_unknown():
    from rtostwin_cli.state import SessionState
    state=SessionState(objects={7: {'name':'', 'generation':1, 'kind':1}})
    assert state.object_label(7)=='unknown'

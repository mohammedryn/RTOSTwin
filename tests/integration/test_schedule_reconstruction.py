"""Frozen schema-2 event vectors and schema-1 rejection."""
import json
import sys
import struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'host/cli/src'))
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


def test_apply_frame_reconstruction_invalidates_on_device_loss():
    from rtostwin_cli.state import SessionState, apply_frame
    from rtostwin_cli.wire import DecodedFrame
    state=SessionState()
    def apply(kind, seq, stamp, payload):
        result=apply_frame(state, DecodedFrame(kind, 9, seq, stamp, payload))
        assert result.accepted, result.issue
    def chunk(kind, body):
        return struct.pack('<HBBIHHI',1,kind,0,1,0,1,len(body))+body
    session=struct.pack('<HHIIIIHHI',1,0x411,1,1000000,1,2,16,128,0)
    build=struct.pack('<20s32sIBBH',bytes(20),bytes(32),1,4,1,2)
    objects=struct.pack('<HIIBBH',1,7,2,1,0,0)
    apply(1,0,0,session); apply(2,1,0,chunk(1,build)); apply(2,2,0,chunk(2,objects))
    events=[(10,0,0x1000,0,7,2),(20,1,0x1003,0,7,2),(30,2,0x1004,0,7,2)]
    payload=struct.pack('<HH',len(events),2)+b''.join(struct.pack('<QIHHII',*event) for event in events)
    apply(3,3,10,payload)
    assert ('run',7,10,20) in state.schedule.intervals
    assert ('blocked',7,20,30) in state.schedule.intervals
    apply(5,4,0,struct.pack('<HHIIIII',1,0,1,0,0,0,0))
    assert state.schedule.unknown and not state.intervals_current
    later=struct.pack('<HHQIHHII',1,2,40,3,0x1000,0,7,2)
    apply(3,5,40,later)
    assert ('ready',7,30,40) not in state.schedule.intervals


def test_schema2_freeze_receipt_matches_contract_files():
    import hashlib
    receipt=json.loads((ROOT/'protocol/v2/fixtures/freeze.json').read_text())['record_schema_2']
    assert receipt['authored_before_codec_changes']
    for name, expected in receipt['sha256'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected


def test_c_hooks_dictionary_and_events_reconstruct_end_to_end(tmp_path):
    import shutil
    import subprocess
    from rtostwin_cli.state import SessionState, apply_frame
    compiler=shutil.which('gcc') or 'C:/MinGW/bin/gcc.exe'
    binary=tmp_path/'event_producer.exe'
    sources=['core/lifecycle.c','core/config.c','core/stats.c','core/clock.c','core/transfer.c',
             'recording/ring.c','recording/recorder.c','protocol/v2_encoder.c','protocol/v2_framer.c','protocol/metadata.c']
    cmd=[compiler,'-std=c99','-Wall','-Wextra','-Werror','-UNDEBUG','-DRTOSTWIN_PROFILE=2','-DRTOSTWIN_COMPILED_CATEGORIES=15']
    for path in ('sdk/include','sdk/src','sdk/adapters/freertos/include','sdk/adapters/freertos/src','tests/unit'):
        cmd+=['-I'+str(ROOT/path)]
    cmd += [str(ROOT/'sdk/src'/name) for name in sources]
    cmd += [str(ROOT/path) for path in ('sdk/adapters/freertos/src/objects.c','sdk/adapters/freertos/src/trace_hooks.c',
                                        'tests/integration/freertos_event_stream.c','tests/unit/fakes/fake_port.c')]
    cmd += ['-o',str(binary)]
    result=subprocess.run(cmd,capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    frames=[bytes.fromhex(line) for line in subprocess.check_output([str(binary)],text=True).splitlines()]
    state=SessionState()
    for raw in frames:
        decoded=list(decode_stream([raw]))
        assert len(decoded)==1 and decoded[0].issue is None
        result=apply_frame(state,decoded[0])
        assert result.accepted,result.issue
    assert state.baseline_current and state.build['record_schema']==2
    assert state.objects[1]['kind']==1 and state.objects[2]['kind']==2
    assert state.object_label(1)=='unknown'
    assert ('run',1,10,20) in state.schedule.intervals
    assert ('blocked',1,20,30) in state.schedule.intervals
    assert ('ready',1,30,35) in state.schedule.intervals
    assert ('run',1,35,40) in state.schedule.intervals
    assert ('irq',5,40,45) in state.schedule.intervals
    assert ('run',1,45,55) in state.schedule.intervals


def test_freertos_priority_inheritance_ready_list_reorder_preserves_anchor():
    # FreeRTOS 11.1.0 xTaskPriorityInherit removes an already-ready mutex
    # holder, then calls prvAddTaskToReadyList, which emits another READY.
    from rtostwin_cli.schedule import ScheduleReconstruction
    s=ScheduleReconstruction()
    s.apply((10,0,0x1004,0,7,2))
    s.apply((15,1,0x1004,0,7,2))
    s.apply((20,2,0x1000,0,7,2))
    assert ('ready',7,10,20) in s.intervals


def test_c_pause_breaks_schedule_continuity_and_recovers(tmp_path):
    import shutil
    import subprocess
    from rtostwin_cli.state import SessionState, apply_frame
    compiler=shutil.which('gcc') or 'C:/MinGW/bin/gcc.exe'
    binary=tmp_path/'event_producer.exe'
    sources=['core/lifecycle.c','core/config.c','core/stats.c','core/clock.c','core/transfer.c',
             'recording/ring.c','recording/recorder.c','protocol/v2_encoder.c','protocol/v2_framer.c','protocol/metadata.c']
    cmd=[compiler,'-std=c99','-Wall','-Wextra','-Werror','-UNDEBUG','-DRTOSTWIN_PROFILE=2','-DRTOSTWIN_COMPILED_CATEGORIES=15']
    for path in ('sdk/include','sdk/src','sdk/adapters/freertos/include','sdk/adapters/freertos/src','tests/unit'):
        cmd+=['-I'+str(ROOT/path)]
    cmd += [str(ROOT/'sdk/src'/name) for name in sources]
    cmd += [str(ROOT/path) for path in ('sdk/adapters/freertos/src/objects.c','sdk/adapters/freertos/src/trace_hooks.c',
                                        'tests/integration/freertos_event_stream.c','tests/unit/fakes/fake_port.c')]
    cmd += ['-o',str(binary)]
    result=subprocess.run(cmd,capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    frames=[bytes.fromhex(line) for line in subprocess.check_output([str(binary), "pause"],text=True).splitlines()]
    state=SessionState()
    for raw in frames:
        decoded=list(decode_stream([raw]))
        assert len(decoded)==1 and decoded[0].issue is None
        result=apply_frame(state,decoded[0])
        assert result.accepted,result.issue
    assert ('run',1,45,55) in state.schedule.intervals
    assert ('blocked',1,55,70) not in state.schedule.intervals
    assert ('irq',7,72,75) in state.schedule.intervals
    assert ('irq',6,56,75) not in state.schedule.intervals
    assert ('ready',1,70,80) in state.schedule.intervals
    assert ('run',1,80,90) in state.schedule.intervals

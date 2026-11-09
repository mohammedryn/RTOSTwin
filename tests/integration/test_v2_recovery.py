"""Actual C producer bytes through the host, under a declared service model."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"host/cli/src"))
from rtostwin_cli.wire import DecodeLimits, decode_stream
from rtostwin_cli.state import SessionState, apply_frame

SOURCES=["core/lifecycle.c","core/config.c","core/stats.c","core/clock.c","core/transfer.c","core/poll.c",
         "recording/ring.c","recording/recorder.c","protocol/v2_encoder.c","protocol/v2_framer.c","protocol/metadata.c"]


@pytest.fixture(scope="module",params=[54,128])
def stream(request,tmp_path_factory):
    compiler=shutil.which("gcc") or "C:/MinGW/bin/gcc.exe"
    binary=tmp_path_factory.mktemp("actual producer")/"producer.exe"
    command=[compiler,"-std=c99","-Wall","-Wextra","-Werror","-UNDEBUG",
             "-DRTOSTWIN_PROFILE=2", "-DRTOSTWIN_FRAME_BYTES="+str(request.param),
             "-I"+str(ROOT/"sdk/include"),"-I"+str(ROOT/"sdk/src"),"-I"+str(ROOT/"tests/unit")]
    command += [str(ROOT/"sdk/src"/name) for name in SOURCES]
    command += [str(ROOT/"tests/integration/stream_producer.c"),str(ROOT/"tests/unit/fakes/fake_port.c"),"-o",str(binary)]
    result=subprocess.run(command,capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    lines=subprocess.check_output([str(binary)],text=True).splitlines()
    return [(int(at)/1000000,bytes.fromhex(data)) for at,data in (line.split() for line in lines)]


def deliver(state, now, raw):
    state.advance_time(now)
    decoded=list(decode_stream([raw],DecodeLimits()))
    assert len(decoded)==1 and decoded[0].issue is None
    result=apply_frame(state,decoded[0])
    assert result.accepted,result.issue


def test_actual_producer_capture_round_trip(stream, tmp_path):
    from rtostwin_cli.capture import CaptureLimits, FileSource, capture_stream

    original = b''.join(raw for _, raw in stream)
    source = tmp_path / 'producer.bin'
    source.write_bytes(original)
    output = tmp_path / 'capture'
    report = capture_stream(FileSource(source), output, CaptureLimits(chunk_bytes=37))
    assert report['completed'] and report['validation_complete']
    assert report['decoded_frames'] == len(stream) and report['decode_errors'] == {}
    assert (output / 'raw.bin').read_bytes() == original
    now = [0.0]
    state = SessionState(clock=lambda: now[0])
    with (output / 'raw.bin').open('rb') as captured:
        for frame in decode_stream(iter(lambda: captured.read(43), b'')):
            assert frame.issue is None
            now[0] += .00001
            result = apply_frame(state, frame)
            assert result.accepted, result.issue
    assert state.baseline_current and state.clock_valid


@pytest.mark.parametrize("join",[0.0007,0.2501,1.001,1.9999])
def test_actual_periodic_replay_recovers_late_join_within_bound(stream,join):
    now=[join]
    state=SessionState(clock=lambda:now[0])
    recovered=None
    for at,raw in stream:
        if at<join: continue
        now[0]=at
        deliver(state,at,raw)
        if state.baseline_current:
            recovered=at;break
    assert recovered is not None and recovered-join<=2.0
    assert state.clock_valid


def test_actual_replay_recovers_after_a_missing_chunk(stream):
    now=[0.0]
    state=SessionState(clock=lambda:now[0])
    dropped=None
    recovered=None
    for at,raw in stream:
        now[0]=at
        if at<0.25: continue
        if dropped is None and raw[3]==2 and raw[26]==1:
            dropped=at;continue
        deliver(state,at,raw)
        if dropped is not None and state.baseline_current:
            recovered=at;break
    assert dropped is not None and recovered is not None
    assert recovered-dropped<=2.0


def test_complete_c_stream_keeps_frames_contiguous_and_makes_overload_visible(stream):
    now=[0.0]
    state=SessionState(clock=lambda:now[0])
    for at,raw in stream:
        now[0]=at
        deliver(state,at,raw)
    assert state.baseline_current and state.clock_valid
    assert state.sequence_gaps==0 and not state.errors
    capacity=int.from_bytes(next(raw for _,raw in stream if raw[3]==1)[46:48],"little")
    if capacity==128:
        assert state.record_gaps==0 and state.intervals_current
        assert state.loss is None or state.loss[2]==0
    else:
        # At one event/frame and one poll/2 ms, 1000 events/s exceeds service.
        assert state.record_gaps>0 and state.loss is not None and state.loss[2]>0
        assert not state.intervals_current


def test_frozen_contract_digests_match_bytes_consumed_by_both_languages():
    import hashlib
    receipt=json.loads((ROOT/"protocol/v2/fixtures/freeze.json").read_text())
    for name,want in receipt["sha256"].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==want,name


def test_failed_epoch_session_with_ready_events_and_corrupt_reannouncement(tmp_path):
    compiler=shutil.which("gcc") or "C:/MinGW/bin/gcc.exe"
    binary=tmp_path/"failure.exe"
    command=[compiler,"-std=c99","-Wall","-Wextra","-Werror","-UNDEBUG",
             "-DRTOSTWIN_PROFILE=2", "-DRTOSTWIN_FRAME_BYTES=54", "-I"+str(ROOT/"sdk/include"),
             "-I"+str(ROOT/"sdk/src"),"-I"+str(ROOT/"tests/unit")]
    command += [str(ROOT/"sdk/src"/name) for name in SOURCES]
    command += [str(ROOT/"tests/integration/stream_producer.c"),str(ROOT/"tests/unit/fakes/fake_port.c"),"-o",str(binary)]
    subprocess.run(command,check=True,capture_output=True)
    lines=subprocess.check_output([str(binary),"failure"],text=True).splitlines()
    state=SessionState(clock=lambda:0.0)
    failed=corrupted=recovered=False
    for line in lines:
        _, outcome, data=line.split()
        raw=bytes.fromhex(data)
        if outcome=='F':
            assert raw[3]==1 and int.from_bytes(raw[28:32],"little")==2
            failed=True
            continue
        if failed and not corrupted and raw[3]==1:
            damaged=bytearray(raw); damaged[-1]^=1
            for frame in decode_stream([bytes(damaged)],DecodeLimits()):
                apply_frame(state,frame)
            corrupted=True
            continue
        deliver(state,0,raw)
        if failed and not recovered:
            if raw[3]==1 and int.from_bytes(raw[28:32],"little")==2:
                recovered=True
            else:
                assert not state.intervals_current
    assert failed and corrupted and recovered
    assert state.session['frequency_hz']==2000000 and state.intervals_current

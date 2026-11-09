"""Actual health-only C producer through the Python recovery state."""
import shutil
import subprocess
import sys
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'host/cli/src'))
from rtostwin_cli.wire import decode_stream
from rtostwin_cli.state import SessionState, apply_frame

@pytest.mark.parametrize('frame_bytes',[54,128])
def test_health_only_producer_recovers_without_events(tmp_path,frame_bytes):
    from test_v2_recovery import SOURCES
    compiler=shutil.which('gcc') or 'C:/MinGW/bin/gcc.exe'; exe=tmp_path/'health.exe'
    command=[compiler,'-std=c99','-Wall','-Wextra','-Werror','-UNDEBUG','-DRTOSTWIN_PROFILE=3',
             f'-DRTOSTWIN_FRAME_BYTES={frame_bytes}','-I'+str(ROOT/'sdk/include'),'-I'+str(ROOT/'sdk/src')]
    command += [str(ROOT/'sdk/src'/name) for name in SOURCES+['health/health.c','health/runtime.c','health/stack.c']]
    command += [str(ROOT/'tests/integration/health_producer.c'),'-o',str(exe)]
    result=subprocess.run(command,capture_output=True,text=True); assert result.returncode==0,result.stderr
    frames=[next(iter(decode_stream([bytes.fromhex(line)]))) for line in subprocess.check_output([str(exe)],text=True).splitlines()]
    assert all(f.type!=3 for f in frames)
    state=SessionState(clock=lambda:0.0); observed=[]; skipped=False; recovered=False
    for frame in frames:
        if frame.type==4 and len(observed)>3 and not skipped:
            skipped=True; continue
        result=apply_frame(state,frame); assert result.accepted,result.issue
        if state.health and state.health['cpu'] is not None:
            observed.append(state.health['cpu'])
            if skipped and state.sequence_gaps: recovered=True
    assert skipped and state.sequence_gaps and recovered
    assert all(abs(value-0.5)<0.001 for value in observed)

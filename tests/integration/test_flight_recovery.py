"""Real frozen C captures, including rearm, through the common host parser."""
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'host/cli/src'))
from rtostwin_cli.state import SessionState, apply_frame
from rtostwin_cli.wire import decode_stream



@pytest.mark.parametrize('frame_bytes', [54, 128])
@pytest.mark.parametrize('mixed_epochs', [False, True])
def test_actual_flight_window_and_rearm(tmp_path, frame_bytes, mixed_epochs):
    from test_v2_recovery import SOURCES
    binary = tmp_path / 'flight.exe'
    command = [shutil.which('gcc') or 'gcc', '-std=c99', '-Wall', '-Wextra', '-Werror',
               '-UNDEBUG', '-DRTOSTWIN_PROFILE=4', f'-DRTOSTWIN_FRAME_BYTES={frame_bytes}',
               '-I'+str(ROOT/'sdk/include'), '-I'+str(ROOT/'sdk/src')]
    if mixed_epochs:
        command += ['-DFLIGHT_MIXED_EPOCHS=1']
    command += [str(ROOT/'sdk/src'/p) for p in SOURCES + ['flight/flight.c', 'flight/trigger.c']]
    command += [str(ROOT/'tests/integration/flight_producer.c'), '-o', str(binary)]
    compiled = subprocess.run(command, capture_output=True, text=True)
    assert compiled.returncode == 0, compiled.stderr
    lines = subprocess.check_output([str(binary)], text=True).splitlines()
    frames = list(decode_stream([bytes.fromhex(line) for line in lines]))
    state = SessionState(clock=lambda: 0.0)
    events, triggers, sessions = [], [], []
    for frame in frames:
        assert frame.issue is None
        accepted = apply_frame(state, frame)
        assert accepted.accepted, accepted.issue
        if frame.type == 1:
            assert struct.unpack_from('<H', frame.payload, 2)[0] & 3 == 2
            sessions.append(struct.unpack_from('<III', frame.payload, 4))
        elif frame.type == 3:
            events += list(state.events)
        elif frame.type == 6:
            triggers.append(state.trigger)
    assert len(events) == 18 and len(triggers) == 4
    assert [e[4] for e in events[:11]] == list(range(29, 40))
    assert events[11][2] == 0x4001 and events[11][4] == 7
    assert events[11][5] == events[11][1]
    assert [e[4] for e in events[12:16]] == [100, 101, 102, 103]
    assert events[16][4] == 200 and events[17][2] == 0x4001
    assert triggers[0][4:7] == (11, 4, 4)
    assert [t[1] for t in triggers] == [3, 4, 3, 4]
    assert triggers[1][4:7] == (11, 4, 4)
    assert triggers[2][4:7] == triggers[3][4:7] == (1, 0, 0)
    assert state.loss[3] == 29  # Intentional history eviction, not recorder drop.
    assert events[16][1] > events[15][1]
    if mixed_epochs:
        assert any(epoch != 0 and hz == 0 and resolution == 0 for epoch, hz, resolution in sessions)
        assert any(hz > 0 for _, hz, _ in sessions)


def test_actual_failed_last_flight_span_reports_loss_before_terminal(tmp_path):
    from test_v2_recovery import SOURCES
    binary = tmp_path / 'flight_failure.exe'
    command = [shutil.which('gcc') or 'gcc', '-std=c99', '-Wall', '-Wextra', '-Werror',
               '-UNDEBUG', '-DRTOSTWIN_PROFILE=4', '-I'+str(ROOT/'sdk/include'),
               '-I'+str(ROOT/'sdk/src')]
    command += [str(ROOT/'sdk/src'/p) for p in SOURCES + ['flight/flight.c', 'flight/trigger.c']]
    command += [str(ROOT/'tests/integration/flight_failure_producer.c'), '-o', str(binary)]
    compiled = subprocess.run(command, capture_output=True, text=True)
    assert compiled.returncode == 0, compiled.stderr
    frames = list(decode_stream([bytes.fromhex(line) for line in
                                 subprocess.check_output([str(binary)], text=True).splitlines()]))
    state = SessionState(clock=lambda: 0.0)
    events, losses, terminal_at = [], [], None
    for index, frame in enumerate(frames):
        assert frame.issue is None
        accepted = apply_frame(state, frame)
        assert accepted.accepted, accepted.issue
        if frame.type == 3:
            events.extend(state.events)
        elif frame.type == 5:
            losses.append((index, state.loss))
        elif frame.type == 6 and state.trigger[1] == 4:
            terminal_at = index
    assert len(events) == 15 and len({event[1] for event in events}) == 15
    assert losses[0][1][3:6] == (25, 0, 0)
    assert losses[-1][1][3:6] == (25, 1, 1)
    assert terminal_at is not None and losses[-1][0] < terminal_at

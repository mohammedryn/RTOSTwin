"""Host capture keeps original bytes and survives bounded source failures."""
from collections import deque
import hashlib
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'host/cli/src'))
from rtostwin_cli.capture import CaptureError, CaptureLimits, FileSource, capture_stream


class Source:
    def __init__(self, chunks):
        self.chunks = deque(chunks)
        self.eof = False
        self.opened = self.closed = 0
        self.reads = []

    def describe(self):
        return {'kind': 'test'}

    def open(self):
        self.opened += 1

    def read(self, size, timeout):
        self.reads.append((size, timeout))
        if not self.chunks:
            self.eof = True
            return b''
        value = self.chunks.popleft()
        if isinstance(value, BaseException):
            raise value
        if len(value) > size:
            self.chunks.appendleft(value[size:])
        return value[:size]

    def close(self):
        self.closed += 1


def vectors():
    data = json.loads((ROOT / 'protocol/v2/fixtures/golden.json').read_text())
    return [bytes.fromhex(row['hex']) for row in data['vectors'] if row['accepted']]


def test_raw_bytes_and_ordered_decode_errors_survive_fragmentation(tmp_path):
    session, metadata = vectors()[:2]
    corrupt = session[:-1] + bytes([session[-1] ^ 1])
    raw = session + corrupt + metadata + session[:10]
    source = Source([raw[i:i + 3] for i in range(0, len(raw), 3)])
    output = tmp_path / 'capture'
    report = capture_stream(source, output, CaptureLimits(chunk_bytes=7))
    assert (output / 'raw.bin').read_bytes() == raw
    assert report['bytes_captured'] == len(raw)
    assert report['decoded_frames'] == 2
    assert report['decode_errors'] == {'crc': 1, 'truncated': 1}
    errors = [json.loads(line) for line in (output / 'errors.jsonl').read_text().splitlines()]
    assert [item['issue'] for item in errors] == ['crc', 'truncated']
    assert report['stop_reason'] == 'eof' and report['completed']
    assert report['raw_sha256'] == hashlib.sha256(raw).hexdigest()
    assert source.opened == source.closed == 1
    assert all(0 < size <= 7 and 0 < timeout <= .05 for size, timeout in source.reads)
    assert json.loads((output / 'capture.json').read_text()) == report


def test_byte_limit_keeps_exact_prefix_and_marks_truncated_frame(tmp_path):
    raw = vectors()[0] * 4
    source = Source([raw])
    report = capture_stream(source, tmp_path / 'bounded', CaptureLimits(max_bytes=61))
    assert (tmp_path / 'bounded/raw.bin').read_bytes() == raw[:61]
    assert report['stop_reason'] == 'byte_limit'
    assert report['bytes_captured'] == 61
    assert report['decode_errors'] == {'truncated': 1}


def test_source_disconnect_retains_raw_prefix_and_failure(tmp_path):
    raw = vectors()[0]
    source = Source([raw, OSError('disconnected')])
    output = tmp_path / 'failed'
    report = capture_stream(source, output, CaptureLimits())
    assert (output / 'raw.bin').read_bytes() == raw
    assert report['bytes_captured'] == len(raw)
    assert not report['completed'] and report['stop_reason'] == 'source_error'
    assert report['source_errors'][0]['phase'] == 'read'
    assert 'disconnected' in report['source_errors'][0]['message']
    assert source.closed == 1


def test_existing_output_is_untouched_and_source_never_opens(tmp_path):
    output = tmp_path / 'existing'
    output.mkdir()
    marker = output / 'raw.bin'
    marker.write_bytes(b'personal capture')
    source = Source([b'x'])
    with pytest.raises(CaptureError, match='exist'):
        capture_stream(source, output, CaptureLimits())
    assert marker.read_bytes() == b'personal capture'
    assert source.opened == source.closed == 0


@pytest.mark.parametrize('settings', [
    {'duration_seconds': 0}, {'duration_seconds': float('nan')},
    {'duration_seconds': float('inf')}, {'duration_seconds': True},
    {'max_bytes': 0}, {'max_bytes': True}, {'chunk_bytes': 65537},
    {'chunk_bytes': 0}, {'read_timeout_seconds': .1}, {'max_frame_bytes': 53},
    {'validation': 'guess'},
])
def test_invalid_limits_fail_without_output(settings, tmp_path):
    with pytest.raises((CaptureError, ValueError)):
        capture_stream(Source([]), tmp_path / 'absent', CaptureLimits(**settings))
    assert not (tmp_path / 'absent').exists()


def test_regular_file_and_raw_legacy_mode(tmp_path):
    raw = b'\xaa\x55legacy\x00\xff'
    original = tmp_path / 'input.bin'
    original.write_bytes(raw)
    report = capture_stream(FileSource(original), tmp_path / 'saved', CaptureLimits(validation='raw'))
    assert (tmp_path / 'saved/raw.bin').read_bytes() == raw
    assert report['bytes_captured'] == len(raw)
    assert report['decoded_frames'] == 0 and report['decode_errors'] == {}
    assert original.read_bytes() == raw


def test_idle_source_obeys_duration_and_remaining_read_timeout(tmp_path):
    now = [0.0]
    source = Source([])
    def idle(size, timeout):
        source.reads.append((size, timeout))
        now[0] += timeout
        return b''
    source.read = idle
    report = capture_stream(source, tmp_path / 'idle', CaptureLimits(duration_seconds=.07), clock=lambda: now[0])
    assert report['stop_reason'] == 'duration' and report['completed']
    assert report['bytes_captured'] == 0 and len(source.reads) == 2
    assert source.reads[1][1] == pytest.approx(.02)
    assert source.closed == 1


def test_interrupt_retains_prefix_and_marks_validation_incomplete(tmp_path):
    raw = vectors()[0]
    source = Source([raw, KeyboardInterrupt()])
    output = tmp_path / 'interrupted'
    report = capture_stream(source, output, CaptureLimits())
    assert (output / 'raw.bin').read_bytes() == raw
    assert report['stop_reason'] == 'interrupted'
    assert report['validation_complete'] is False
    assert source.closed == 1


@pytest.mark.parametrize('phase', ['open', 'close'])
def test_source_resource_failures_are_reported_and_closed(phase, tmp_path):
    source = Source([vectors()[0]])
    def fail():
        if phase == 'close':
            source.closed += 1
        raise OSError(phase + ' failed')
    setattr(source, phase, fail)
    report = capture_stream(source, tmp_path / phase, CaptureLimits())
    assert report['source_errors'][0]['phase'] == phase
    assert not report['completed'] and source.closed == 1


def test_source_cannot_return_more_bytes_than_requested(tmp_path):
    source = Source([])
    source.read = lambda size, timeout: b'x' * (size + 1)
    report = capture_stream(source, tmp_path / 'oversize', CaptureLimits(chunk_bytes=8))
    assert not report['completed'] and report['bytes_captured'] == 0
    assert 'bounded byte contract' in report['source_errors'][0]['message']


def test_output_failure_retains_prefix_and_closes_source(tmp_path, monkeypatch):
    raw = vectors()[0]
    source = Source([raw, raw])
    original_open = Path.open
    class Writer:
        def __init__(self, stream):
            self.stream, self.calls = stream, 0
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return self.stream.__exit__(*args)
        def write(self, data):
            self.calls += 1
            if self.calls == 2:
                raise OSError('disk failed')
            return self.stream.write(data)
    def opening(path, *args, **kwargs):
        stream = original_open(path, *args, **kwargs)
        return Writer(stream) if path.name == 'raw.bin' and args and args[0] == 'xb' else stream
    monkeypatch.setattr(Path, 'open', opening)
    output = tmp_path / 'output-failure'
    with pytest.raises(CaptureError, match='partial data retained'):
        capture_stream(source, output, CaptureLimits())
    assert (output / 'raw.bin').read_bytes() == raw
    assert source.closed == 1

@pytest.mark.parametrize('phase', ['open', 'read', 'outside', 'close'])
def test_interrupt_persists_incomplete_report(phase, tmp_path, monkeypatch):
    source = Source([b'prefix', KeyboardInterrupt()] if phase == 'read' else [b'prefix'])
    if phase in ('open', 'close'):
        def interrupt():
            raise KeyboardInterrupt()
        setattr(source, phase, interrupt)
    if phase == 'outside':
        source = Source([b''])
        monkeypatch.setattr('rtostwin_cli.capture.time.sleep', lambda _: (_ for _ in ()).throw(KeyboardInterrupt()))
    output = tmp_path / phase
    report = capture_stream(source, output, CaptureLimits())
    assert report['stop_reason'] == 'interrupted'
    assert report['completed'] is False and report['validation_complete'] is False
    assert json.loads((output / 'capture.json').read_text()) == report
    assert (output / 'raw.bin').read_bytes() == (b'prefix' if phase in ('read', 'close') else b'')

@pytest.mark.parametrize('phase', ['read', 'close'])
def test_diagnostics_are_bounded_for_large_exception(phase, tmp_path):
    source = Source([OSError('x' * 1000000)] if phase == 'read' else [])
    if phase == 'close':
        source.close = lambda: (_ for _ in ()).throw(OSError('x' * 1000000))
    output = tmp_path / phase
    report = capture_stream(source, output, CaptureLimits())
    assert len(report['source_errors'][0]['message']) <= 1024
    assert 'truncat' in report['source_errors'][0]['message'].lower()
    assert (output / 'errors.jsonl').stat().st_size < 2048


def test_custom_exception_string_is_not_evaluated(tmp_path):
    class UnsafeError(Exception):
        def __str__(self):
            raise AssertionError('unbounded conversion')
    report = capture_stream(Source([UnsafeError()]), tmp_path / 'custom', CaptureLimits())
    assert not report['completed'] and report['source_errors']

@pytest.mark.parametrize('description', [{'kind': 'x' * 20000}, {'nested': {'nested': {}}}])
def test_metadata_rejected_before_output_creation(description, tmp_path):
    source = Source([])
    source.describe = lambda: description
    output = tmp_path / 'invalid'
    with pytest.raises(CaptureError, match='description'):
        capture_stream(source, output, CaptureLimits())
    assert not output.exists() and source.opened == 0

@pytest.mark.parametrize('bad_eof', ['raise', 'nonbool'])
def test_data_survives_bad_eof_indicator(bad_eof, tmp_path):
    class BadEOF(Source):
        @property
        def eof(self):
            if bad_eof == 'raise':
                raise OSError('bad eof')
            return 'yes'
        @eof.setter
        def eof(self, value):
            pass
    output = tmp_path / bad_eof
    report = capture_stream(BadEOF([b'prefix']), output, CaptureLimits())
    assert (output / 'raw.bin').read_bytes() == b'prefix'
    assert report['bytes_captured'] == 6 and not report['completed']
    assert report['source_errors'][0]['phase'] == 'read'

@pytest.mark.parametrize('phase', ['open', 'read'])
def test_interrupt_then_close_error_preserves_interruption_and_prefix(phase, tmp_path):
    source = Source([b'prefix', KeyboardInterrupt()] if phase == 'read' else [])
    if phase == 'open':
        def interrupt_open():
            raise KeyboardInterrupt()
        source.open = interrupt_open
    def fail_close():
        raise OSError('close failed')
    source.close = fail_close
    output = tmp_path / phase
    report = capture_stream(source, output, CaptureLimits())
    assert report['stop_reason'] == 'interrupted'
    assert report['completed'] is False and report['validation_complete'] is False
    assert report['source_errors'][0]['phase'] == 'close'
    assert (output / 'raw.bin').read_bytes() == (b'prefix' if phase == 'read' else b'')
    assert json.loads((output / 'capture.json').read_text()) == report

import os
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'host/cli/src'))
from rtostwin_cli.capture import CaptureError, CaptureLimits, capture_stream
from rtostwin_cli.capture_sources import SerialSource, StdinSource


def test_redirected_stdin_is_binary_and_remains_open(tmp_path):
    raw = b'\x00\x1a\r\n\xff' * 40
    path = tmp_path / 'input.bin'
    path.write_bytes(raw)
    with path.open('rb') as stream:
        source = StdinSource(stream)
        report = capture_stream(source, tmp_path / 'saved', CaptureLimits(validation='raw', chunk_bytes=7))
        assert not stream.closed and source._descriptor is None
    assert report['stop_reason'] == 'eof'
    assert (tmp_path / 'saved/raw.bin').read_bytes() == raw


def test_idle_stdin_pipe_times_out_without_leaving_a_reader(tmp_path):
    read_fd, write_fd = os.pipe()
    try:
        with os.fdopen(read_fd, 'rb', buffering=0) as stream:
            source = StdinSource(stream)
            report = capture_stream(source, tmp_path / 'idle', CaptureLimits(validation='raw', duration_seconds=.03))
            assert report['stop_reason'] == 'duration' and report['bytes_captured'] == 0
            assert not stream.closed and source._descriptor is None
            os.write(write_fd, b'next consumer')
            assert stream.read(13) == b'next consumer'
    finally:
        os.close(write_fd)


def test_stdin_pipe_preserves_data_and_detects_closed_writer(tmp_path):
    read_fd, write_fd = os.pipe()
    raw = b'\x00\xff\x1a' * 20
    os.write(write_fd, raw)
    os.close(write_fd)
    with os.fdopen(read_fd, 'rb', buffering=0) as stream:
        report = capture_stream(StdinSource(stream), tmp_path / 'pipe', CaptureLimits(validation='raw', chunk_bytes=11))
    assert report['stop_reason'] == 'eof'
    assert (tmp_path / 'pipe/raw.bin').read_bytes() == raw


class Serial:
    def __init__(self, data=b'abc'):
        self.data = data
        self.dtr = self.rts = True
        self.opened = self.closed = 0
        self.timeout = None
    def open(self):
        assert self.dtr is self.rts is False
        self.opened += 1
    def read(self, size):
        assert 0 < self.timeout <= .05
        data, self.data = self.data[:size], self.data[size:]
        return data
    def close(self):
        self.closed += 1


def test_serial_opens_after_output_check_with_explicit_lines_and_timeout(tmp_path):
    device = Serial()
    settings = {}
    def factory(port, **kwargs):
        settings.update(port=port, **kwargs)
        return device
    source = SerialSource('COM7', 921600, _factory=factory)
    assert device.opened == 0
    report = capture_stream(source, tmp_path / 'serial', CaptureLimits(max_bytes=3, validation='raw'))
    assert report['bytes_captured'] == 3 and (tmp_path / 'serial/raw.bin').read_bytes() == b'abc'
    assert settings['do_not_open'] is True
    assert settings['bytesize'] == 8 and settings['stopbits'] == 1 and settings['parity'] == 'N'
    assert not any(settings[key] for key in ('xonxoff', 'rtscts', 'dsrdtr'))
    assert device.opened == device.closed == 1


def test_existing_output_does_not_open_serial_device(tmp_path):
    device = Serial()
    output = tmp_path / 'existing'
    output.mkdir()
    with pytest.raises(CaptureError):
        capture_stream(SerialSource('COM7', _factory=lambda *a, **k: device), output, CaptureLimits())
    assert device.opened == device.closed == 0


def test_serial_read_does_not_reconfigure_an_unchanged_timeout():
    class CountingSerial(Serial):
        def __init__(self):
            self.updates = []
            super().__init__()

        @property
        def timeout(self):
            return self._timeout

        @timeout.setter
        def timeout(self, value):
            self.updates.append(value)
            self._timeout = value

        @property
        def in_waiting(self):
            return len(self.data)

    device = CountingSerial()
    source = SerialSource('COM7', _factory=lambda *a, **k: device)
    source.open()
    source.read(1, .05)
    source.read(1, .05)
    source.read(1, .02)
    source.close()
    assert device.updates == [None, .05]


def test_serial_deadline_read_does_not_reconfigure_open_port():
    class Device(Serial):
        def __init__(self):
            super().__init__(b'abc')
            self.timeout = .05
            self.timeout_changes = []

        @property
        def in_waiting(self):
            return len(self.data)

        def __setattr__(self, name, value):
            if name == 'timeout' and 'timeout_changes' in self.__dict__:
                self.timeout_changes.append(value)
            super().__setattr__(name, value)

    device = Device()
    source = SerialSource('COM7', _factory=lambda *a, **k: device)
    source.open()
    assert source.read(2, .01) == b'ab'
    assert source.read(2, .01) == b'c'
    assert source.read(2, .005) == b''
    source.close()
    assert device.timeout_changes == []


@pytest.mark.parametrize('port,baud', [('', 9600), ('rfc2217://example:1', 9600), ('COM1', 0), ('COM1', True)])
def test_invalid_serial_selection_fails_before_factory(port, baud):
    def forbidden(*args, **kwargs):
        raise AssertionError('invalid selection reached serial factory')
    with pytest.raises(CaptureError):
        SerialSource(port, baud, _factory=forbidden)


def test_real_optional_serial_loopback(tmp_path):
    pytest.importorskip('serial', reason='Install the pinned optional capture extra for pyserial loopback')
    source = SerialSource('loop://')
    original_open = source.open
    def preload():
        original_open()
        source._device.write(b'\x00\xffloopback')
    source.open = preload
    report = capture_stream(source, tmp_path / 'loop', CaptureLimits(max_bytes=10, validation='raw'))
    assert report['source']['kind'] == 'serial-loopback'
    assert (tmp_path / 'loop/raw.bin').read_bytes() == b'\x00\xffloopback'

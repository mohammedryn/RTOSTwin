"""Binary capture inputs with bounded idle waits and explicit resource ownership."""
import os
import select
import stat
import sys
import time

from .capture import CaptureError


class StdinSource:
    """Borrow a redirected file/pipe; close only our duplicate descriptor.

    The source must be the sole reader. No background thread can outlive a timed
    capture and consume bytes intended for a later command.
    """
    def __init__(self, stream=None):
        stream = sys.stdin.buffer if stream is None else stream
        try:
            self._borrowed = stream.fileno()
            mode = os.fstat(self._borrowed).st_mode
            if os.isatty(self._borrowed) or not (stat.S_ISREG(mode) or stat.S_ISFIFO(mode)):
                raise CaptureError('Pipe binary data or redirect a regular file to stdin capture')
        except (OSError, ValueError, AttributeError) as exc:
            raise CaptureError('Binary stdin must be a redirected regular file or pipe') from exc
        self._regular = stat.S_ISREG(mode)
        self._descriptor = None
        self.eof = False

    def describe(self):
        return {'kind': 'stdin', 'input_type': 'file' if self._regular else 'pipe'}

    def open(self):
        self._descriptor = os.dup(self._borrowed)
        self.eof = False
        mode = os.fstat(self._descriptor).st_mode
        if not (stat.S_ISREG(mode) or stat.S_ISFIFO(mode)):
            raise CaptureError('Binary stdin must remain a regular file or pipe')
        self._regular = stat.S_ISREG(mode)
        if os.name == 'nt':
            import ctypes
            from ctypes import wintypes
            import msvcrt
            msvcrt.setmode(self._descriptor, os.O_BINARY)
            self._handle = msvcrt.get_osfhandle(self._descriptor)
            self._kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            self._kernel.GetFileType.argtypes = (wintypes.HANDLE,)
            self._kernel.GetFileType.restype = wintypes.DWORD
            kind = self._kernel.GetFileType(self._handle)
            if kind not in (1, 3):  # FILE_TYPE_DISK, FILE_TYPE_PIPE
                raise CaptureError('Windows stdin capture needs a file or pipe')
            self._regular = kind == 1
            self._kernel.PeekNamedPipe.argtypes = (
                wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
                ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD),
                ctypes.POINTER(wintypes.DWORD),
            )
            self._kernel.PeekNamedPipe.restype = wintypes.BOOL

    def read(self, size, timeout):
        if not self._regular:
            if os.name == 'nt':
                return self._read_windows_pipe(size, timeout)
            ready, _, _ = select.select([self._descriptor], [], [], timeout)
            if not ready:
                return b''
        data = os.read(self._descriptor, size)
        self.eof = not data
        return data

    def _read_windows_pipe(self, size, timeout):
        import ctypes
        from ctypes import wintypes
        deadline = time.monotonic() + timeout
        while True:
            available = wintypes.DWORD()
            if not self._kernel.PeekNamedPipe(self._handle, None, 0, None, ctypes.byref(available), None):
                error = ctypes.get_last_error()
                if error in (109, 232, 233):  # broken/closing/disconnected pipe
                    self.eof = True
                    return b''
                raise ctypes.WinError(error)
            if available.value:
                data = os.read(self._descriptor, min(size, available.value))
                self.eof = not data
                return data
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return b''
            time.sleep(min(.005, remaining))

    def close(self):
        if self._descriptor is not None:
            descriptor, self._descriptor = self._descriptor, None
            os.close(descriptor)


class SerialSource:
    """Read 8N1 bytes; never send reset/handshake commands or acknowledgments."""
    def __init__(self, port, baudrate=921600, *, _factory=None):
        if (not isinstance(port, str) or not 1 <= len(port) <= 2048 or not port.strip() or any(c in port for c in '\x00\r\n')
                or '://' in port and port != 'loop://'):
            raise CaptureError('Select a serial device or the local loop:// diagnostic source')
        if type(baudrate) is not int or not 1 <= baudrate <= 0xffffffff:
            raise CaptureError('baudrate must be a positive 32-bit integer')
        self.port, self.baudrate = port, baudrate
        self._device = None
        self.eof = False
        self._driver_version = 'injected'
        if _factory is None:
            try:
                import serial
            except ImportError as exc:
                raise CaptureError('Serial capture requires the optional extra: pip install "rtostwin-cli[capture]"') from exc
            if getattr(serial, '__version__', None) != '3.5':
                raise CaptureError('Serial capture requires the pinned pyserial==3.5 dependency')
            _factory = serial.serial_for_url
            self._driver_version = serial.__version__
        self._factory = _factory

    def describe(self):
        return {'kind': 'serial-loopback' if self.port == 'loop://' else 'serial',
                'port': self.port, 'baudrate': self.baudrate, 'data_bits': 8,
                'parity': 'N', 'stop_bits': 1, 'dtr': False, 'rts': False,
                'flow_control': 'none', 'driver': 'pyserial', 'driver_version': self._driver_version}

    def open(self):
        self._device = self._factory(self.port, do_not_open=True, baudrate=self.baudrate,
                                     bytesize=8, parity='N', stopbits=1, timeout=.05,
                                     write_timeout=.05, xonxoff=False, rtscts=False, dsrdtr=False)
        # Set inactive state before open. OS/drivers may still pulse these lines;
        # see the pySerial API reference in the capture guide.
        self._device.dtr = False
        self._device.rts = False
        self._device.open()

    def read(self, size, timeout):
        # Windows can discard bytes when an open serial port is reconfigured.
        # Use the fixed timeout normally; near a shorter deadline, read only
        # bytes already buffered and poll briefly instead of changing it.
        if self._device.timeout is None:
            self._device.timeout = timeout
        if timeout < self._device.timeout:
            deadline = time.monotonic() + timeout
            while True:
                available = self._device.in_waiting
                if available:
                    return self._device.read(min(size, available))
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return b''
                time.sleep(min(.001, remaining))
        return self._device.read(size)

    def close(self):
        if self._device is not None:
            self._device.close()
            self._device = None

"""Bounded raw capture independent of the optional metrics bridge."""
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import time
from typing import Protocol

from .wire import DecodeLimits, decode_stream


class CaptureError(ValueError):
    """Invalid capture request or output that could not be preserved."""


@dataclass(frozen=True)
class CaptureLimits:
    max_bytes: int = 64 * 1024 * 1024
    duration_seconds: float = 10.0
    chunk_bytes: int = 4096
    read_timeout_seconds: float = .05
    max_frame_bytes: int = 512
    validation: str = 'v2'

    def __post_init__(self):
        for key, minimum, maximum in (
            ('max_bytes', 1, 2**63 - 1), ('chunk_bytes', 1, 65536),
            ('max_frame_bytes', 54, 65535),
        ):
            value = getattr(self, key)
            if type(value) is not int or not minimum <= value <= maximum:
                raise CaptureError(f'{key} must be an integer in [{minimum}, {maximum}]')
        for key, maximum in (('duration_seconds', None), ('read_timeout_seconds', .05)):
            value = getattr(self, key)
            if (type(value) not in (int, float) or not math.isfinite(value)
                    or value <= 0 or maximum is not None and value > maximum):
                raise CaptureError(f'{key} must be finite and positive' + (f', at most {maximum}' if maximum else ''))
        if self.validation not in ('raw', 'v2'):
            raise CaptureError('validation must be raw or v2')


class CaptureSource(Protocol):
    """Sole reader; read returns at most size bytes within its timeout.

    Empty data is an idle read unless eof is true. close must tolerate a failed
    open. Sources own resources they open; borrowed stdin must not be closed.
    """
    eof: bool

    def describe(self) -> dict: ...
    def open(self) -> None: ...
    def read(self, size: int, timeout: float) -> bytes: ...
    def close(self) -> None: ...


class FileSource:
    def __init__(self, path: Path):
        self.path = Path(path).resolve()
        if not stat.S_ISREG(self.path.stat().st_mode):
            raise CaptureError('File capture input must be a regular file')
        self.eof = False
        self._stream = None

    def describe(self):
        return {'kind': 'file', 'path': str(self.path)}

    def open(self):
        self.eof = False
        descriptor = os.open(self.path, os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NONBLOCK', 0))
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise CaptureError('File capture input changed to a nonregular file')
            self._stream = os.fdopen(descriptor, 'rb')
        except BaseException:
            os.close(descriptor)
            raise

    def read(self, size, timeout):
        data = self._stream.read(size)
        self.eof = not data
        return data

    def close(self):
        if self._stream is not None:
            self._stream.close()
            self._stream = None


def capture_stream(source: CaptureSource, output: Path, limits: CaptureLimits, *, clock=time.monotonic):
    """Create a fresh bundle, retaining invalid bytes and partial failed captures.

    Decoder errors describe the stream, rather than an I/O failure. Duration is
    checked between bounded reads; this is not a hard real-time disk-I/O limit.
    An existing output is refused before the source is opened.
    """
    if not isinstance(limits, CaptureLimits):
        raise CaptureError('limits must be CaptureLimits')
    # Metadata is a flat JSON object: at most 16 entries, keys up to 64
    # characters, and strings up to 2048 characters. Reject containers and
    # large integers before JSON encoding so encoding work stays bounded.
    description = source.describe()
    if type(description) is not dict or len(description) > 16:
        raise CaptureError('Source description must be a bounded JSON object')
    for key, value in description.items():
        if (type(key) is not str or len(key) > 64
                or not (value is None or type(value) is bool
                        or type(value) is str and len(value) <= 2048
                        or type(value) is int and value.bit_length() <= 63
                        or type(value) is float and math.isfinite(value))):
            raise CaptureError('Source description must be a bounded JSON object')
    description = dict(description)
    output = Path(output).absolute()
    try:
        output.mkdir()
    except OSError as exc:
        raise CaptureError(f'Capture output must not exist and its parent must be writable: {output}: {exc}') from exc
    report = {'schema_version': 1, 'kind': 'rtostwin-raw-capture', 'source': description,
              'limits': asdict(limits), 'bytes_captured': 0, 'decoded_frames': 0,
              'decode_errors': {}, 'source_errors': [], 'stop_reason': None,
              'completed': True, 'validation_complete': False,
              'duration_seconds': 0.0, 'raw_sha256': None}
    started = clock()
    digest = hashlib.sha256()

    try:
        with (output / 'raw.bin').open('xb') as raw, (output / 'errors.jsonl').open('x', encoding='utf-8', newline='\n') as errors:
            def error(phase, exc):
                # Never call arbitrary exception __str__: even built-in error
                # messages may be huge. Only copy a bounded plain-string arg.
                args = BaseException.args.__get__(exc)
                message = args[0] if args and type(args[0]) is str else type(exc).__name__[:128]
                if len(message) > 1024:
                    message = message[:1008] + '... [truncated]'
                item = {'kind': 'source', 'phase': phase, 'message': message,
                        'read_bytes': report['bytes_captured']}
                report['source_errors'].append(item)
                errors.write(json.dumps(item, sort_keys=True) + '\n')
                report['completed'] = False

            def chunks():
                while True:
                    remaining = limits.max_bytes - report['bytes_captured']
                    if remaining == 0:
                        report['stop_reason'] = 'byte_limit'
                        return
                    left = limits.duration_seconds - (clock() - started)
                    if left <= 0:
                        report['stop_reason'] = 'duration'
                        return
                    size = min(limits.chunk_bytes, remaining)
                    try:
                        data = source.read(size, min(left, limits.read_timeout_seconds))
                        if not isinstance(data, bytes) or len(data) > size:
                            raise CaptureError('Source read violated its bounded byte contract')
                    except KeyboardInterrupt:
                        report['stop_reason'] = 'interrupted'
                        return
                    except Exception as exc:
                        error('read', exc)
                        report['stop_reason'] = 'source_error'
                        return
                    if data:
                        if raw.write(data) != len(data):
                            raise OSError('Short capture output write')
                        digest.update(data)
                        report['bytes_captured'] += len(data)
                        yield data
                    try:
                        at_eof = source.eof
                        if type(at_eof) is not bool:
                            raise CaptureError('Source EOF indicator must be boolean')
                    except KeyboardInterrupt:
                        report['stop_reason'] = 'interrupted'
                        return
                    except Exception as exc:
                        error('read', exc)
                        report['stop_reason'] = 'source_error'
                        return
                    if not data and at_eof:
                        report['stop_reason'] = 'eof'
                        return
                    elif not data:
                        # An application source may return an immediate idle read.
                        # Avoid spinning even when that source needs no OS wait.
                        idle = min(.001, limits.duration_seconds - (clock() - started))
                        if idle > 0:
                            time.sleep(idle)

            try:
                source.open()
            except KeyboardInterrupt:
                report['stop_reason'] = 'interrupted'
            except Exception as exc:
                error('open', exc)
                report['stop_reason'] = 'source_error'
            else:
                try:
                    if limits.validation == 'raw':
                        for _ in chunks():
                            pass
                    else:
                        for frame in decode_stream(chunks(), DecodeLimits(max_frame_bytes=limits.max_frame_bytes)):
                            if frame.issue:
                                counts = report['decode_errors']
                                counts[frame.issue] = counts.get(frame.issue, 0) + 1
                                errors.write(json.dumps({'kind': 'decoder', 'issue': frame.issue,
                                                         'read_bytes': report['bytes_captured']}, sort_keys=True) + '\n')
                            else:
                                report['decoded_frames'] += 1
                        report['validation_complete'] = report['stop_reason'] != 'interrupted'
                except KeyboardInterrupt:
                    report['stop_reason'] = 'interrupted'
            finally:
                try:
                    source.close()
                except KeyboardInterrupt:
                    report['stop_reason'] = 'interrupted'
                except Exception as exc:
                    error('close', exc)
                    if report['stop_reason'] not in ('source_error', 'interrupted'):
                        report['stop_reason'] = 'close_error'
        if report['stop_reason'] == 'interrupted':
            report['completed'] = False
            report['validation_complete'] = False
        report['duration_seconds'] = max(0.0, clock() - started)
        report['raw_sha256'] = digest.hexdigest()
        (output / 'capture.json').write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + '\n', encoding='utf-8')
    except OSError as exc:
        raise CaptureError(f'Capture output failed; partial data retained at {output}: {exc}') from exc
    return report

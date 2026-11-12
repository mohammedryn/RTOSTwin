"""Bounded offline v2 analysis using the production framing/recovery state."""
from collections import Counter
from dataclasses import asdict, dataclass, field
import hashlib
import json
import os
from pathlib import Path
import stat
import struct

from .state import SessionState, apply_frame
from .symbols import load_symbols
from .wire import DecodeLimits, decode_stream


class CaptureDecodeError(ValueError):
    pass


@dataclass(frozen=True)
class CaptureDecodeLimits:
    max_bytes: int = 64 * 1024 * 1024
    max_events: int = 100000
    max_sessions: int = 32
    max_panics: int = 64
    max_frame_bytes: int = 512

    def __post_init__(self):
        bounds = ((self.max_bytes, 1, 1024 * 1024 * 1024), (self.max_events, 1, 1000000),
                  (self.max_sessions, 1, 256), (self.max_panics, 1, 1024),
                  (self.max_frame_bytes, 54, 65535))
        if any(type(value) is not int or not low <= value <= high for value, low, high in bounds):
            raise CaptureDecodeError('Invalid offline decode limits')


@dataclass(frozen=True)
class CaptureEvent:
    session_id: int
    epoch: int | None
    timestamp: int
    sequence: int
    id: int
    flags: int
    arg0: int
    arg1: int
    frequency_hz: int | None
    object_name: str = 'unknown'


@dataclass(frozen=True)
class CapturePanic:
    session_id: int
    captured_session_id: int
    epoch: int
    reason: int
    validity: int
    firmware_id: str
    configuration_fingerprint: int
    timestamp: int | None
    registers: dict
    symbol_status: str
    symbols: dict = field(default_factory=dict)
    symbol_notice: str = ''
    raw_hex: str = ''


@dataclass(frozen=True)
class DecodedCapture:
    path: str
    raw_sha256: str
    bytes_read: int
    frame_count: int
    sessions: tuple
    events: tuple[CaptureEvent, ...]
    panics: tuple[CapturePanic, ...]
    losses: tuple
    triggers: tuple
    diagnostics: dict
    sequence_gaps: int
    record_gaps: int
    incomplete_transactions: int
    limitations: tuple[str, ...]
    capture_provenance: dict = field(default_factory=dict)

    def to_dict(self):
        return asdict(self)


def _panic(session_id, data, elf, toolchain_bin):
    validity = struct.unpack_from('<I', data, 52)[0]
    registers = {}
    for bit, offset, name in [(1, 56, 'MSP'), (2, 60, 'PSP'), (3, 64, 'EXC_RETURN'),
                              (4, 240, 'CONTROL'), (5, 244, 'PRIMASK')]:
        if validity & (1 << bit):
            registers[name] = struct.unpack_from('<I', data, offset)[0]
    if validity & 1:
        registers.update(zip(('R0', 'R1', 'R2', 'R3', 'R12', 'LR', 'PC', 'xPSR'),
                             struct.unpack_from('<8I', data, 68)))
    for bit, name in enumerate(('CFSR', 'HFSR', 'DFSR', 'MMFAR', 'BFAR', 'AFSR', 'SHCSR', 'ICSR')):
        if validity & (1 << (8 + bit)):
            registers[name] = struct.unpack_from('<I', data, 100 + 4 * bit)[0]
    known_id = data[8:28] if validity & 128 else None
    status, notice, symbols = 'not_requested', 'No ELF was supplied.', {}
    if elf is not None:
        table = load_symbols(elf, known_id, toolchain_bin=toolchain_bin)
        status, notice = table.status, table.notice
        for name in ('PC', 'LR'):
            match = table.resolve(registers[name]) if name in registers else None
            if match is not None:
                symbols[name] = match
    return CapturePanic(session_id, struct.unpack_from('<I', data, 28)[0],
                        struct.unpack_from('<I', data, 32)[0], struct.unpack_from('<I', data, 48)[0],
                        validity, known_id.hex() if known_id else 'unknown',
                        struct.unpack_from('<I', data, 236)[0],
                        struct.unpack_from('<Q', data, 40)[0] if validity & (1 << 16) else None,
                        registers, status, symbols, notice[:1024], data.hex())


def _capture_provenance(metadata):
    """Retain bounded capture claims; reject malformed data rather than invent values."""
    result = {}
    for name in ('completed', 'validation_complete'):
        if name in metadata:
            if type(metadata[name]) is not bool:
                raise ValueError('invalid capture boolean')
            result[name] = metadata[name]
    if 'stop_reason' in metadata:
        value = metadata['stop_reason']
        if value is not None and (type(value) is not str or len(value) > 1024):
            raise ValueError('invalid capture stop reason')
        result['stop_reason'] = value
    if 'source_errors' in metadata:
        errors = metadata['source_errors']
        if type(errors) is not list or len(errors) > 16:
            raise ValueError('invalid capture source errors')
        retained = []
        for error in errors:
            if type(error) is not dict or len(error) > 4 or set(error) - {'kind', 'phase', 'message', 'read_bytes'}:
                raise ValueError('invalid capture source error')
            item = {}
            for key, value in error.items():
                if key == 'read_bytes':
                    if type(value) is not int or not 0 <= value <= 2**63 - 1:
                        raise ValueError('invalid capture error byte count')
                elif type(value) is not str or len(value) > 1024:
                    raise ValueError('invalid capture error text')
                item[key] = value
            retained.append(item)
        result['source_errors'] = retained
    return result


def decode_capture(path, elf=None, *, limits=None, toolchain_bin=None):
    limits = limits or CaptureDecodeLimits()
    selected = Path(path)
    bundle = selected if selected.is_dir() else None
    raw = (selected/'raw.bin' if bundle else selected).resolve()
    states, event_counts, panic_seen = {}, Counter(), set()
    events, panics, losses, triggers = [], [], [], []
    diagnostics = Counter()
    provenance = {}
    digest = hashlib.sha256()
    consumed = frames = incomplete = 0
    wire_limits = DecodeLimits(max_frame_bytes=limits.max_frame_bytes)
    limitations = ['Offline bytes lack arrival times; the reassembly TTL cannot be verified.',
                   'Frame, record, device and CRC losses are separate observations, not an exact missing-event sum.',
                   'No hardware timing, reset cause or complete timeline is certified by this decode.']

    def chunks(source):
        nonlocal consumed
        while True:
            chunk = source.read(min(65536, limits.max_bytes - consumed + 1))
            if not chunk:
                return
            consumed += len(chunk)
            if consumed > limits.max_bytes:
                raise CaptureDecodeError('Capture exceeds the configured byte limit')
            digest.update(chunk)
            yield chunk

    try:
        if not stat.S_ISREG(raw.stat().st_mode):
            raise CaptureDecodeError('Capture must be a regular file')
        with raw.open('rb') as source:
            before = os.fstat(source.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_size > limits.max_bytes:
                raise CaptureDecodeError('Capture must be a regular file within the configured byte limit')
            for frame in decode_stream(chunks(source), wire_limits):
                if frame.issue:
                    diagnostics[frame.issue] += 1
                    for state in states.values():
                        incomplete += len(state._partial)
                        apply_frame(state, frame)
                    continue
                frames += 1
                if frame.session_id not in states:
                    if len(states) >= limits.max_sessions:
                        raise CaptureDecodeError('Capture exceeds the configured session limit')
                    # Offline deterministic replay cannot infer missing arrival timestamps.
                    states[frame.session_id] = SessionState(limits=wire_limits, clock=lambda: 0.0)
                state = states[frame.session_id]
                pending = set(state._partial)
                accepted = apply_frame(state, frame)
                removed = pending.difference(state._partial)
                if accepted.accepted and frame.type in (2, 4, 7):
                    subtype, transaction = frame.payload[2], struct.unpack_from('<I', frame.payload, 4)[0]
                    completed = state._completed.get((frame.type, subtype), {})
                    if completed.get('transaction') == transaction:
                        removed.discard((frame.type, subtype, transaction))
                incomplete += len(removed)
                if not accepted.accepted:
                    diagnostics[accepted.issue or 'rejected'] += 1
                    continue
                if frame.type == 3:
                    if len(events) + len(state.events) > limits.max_events:
                        raise CaptureDecodeError('Capture exceeds the configured event limit')
                    clock = state.session or {}
                    known_clock = state.clock_context_current
                    for stamp, seq, ident, flags, arg0, arg1 in state.events:
                        object_event = ident in (0x1000, 0x1001, 0x1002, 0x1003, 0x1004,
                                                 0x3000, 0x3001, 0x3002, 0x3010, 0x3011)
                        label = state.object_label(arg0) if object_event and state.metadata_replay_current else 'unknown'
                        events.append(CaptureEvent(frame.session_id, clock.get('epoch'), stamp, seq,
                                                   ident, flags, arg0, arg1,
                                                   clock.get('frequency_hz') if known_clock else None, label))
                        event_counts[frame.session_id] += 1
                elif frame.type == 5:
                    if len(losses) < limits.max_events:
                        losses.append({'session_id': frame.session_id, 'values': state.loss})
                    else:
                        raise CaptureDecodeError('Capture exceeds the configured loss-record limit')
                elif frame.type == 6:
                    if len(triggers) >= limits.max_events:
                        raise CaptureDecodeError('Capture exceeds the configured trigger limit')
                    triggers.append({'session_id': frame.session_id, 'values': state.trigger})
                elif frame.type == 7 and state.panic:
                    body = state.panic['raw']
                    key = (frame.session_id, hashlib.sha256(body).digest())
                    if key not in panic_seen:
                        if len(panics) >= limits.max_panics:
                            raise CaptureDecodeError('Capture exceeds the configured panic limit')
                        panic_seen.add(key)
                        panics.append(_panic(frame.session_id, body, elf, toolchain_bin))
            after = os.fstat(source.fileno())
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                diagnostics['source_changed'] += 1
    except OSError as error:
        raise CaptureDecodeError(str(error)) from error
    incomplete += sum(len(s._partial) for s in states.values())
    if incomplete:
        diagnostics['incomplete_transaction'] += incomplete
    if bundle and (bundle/'capture.json').exists():
        try:
            metadata_path = bundle/'capture.json'
            with metadata_path.open('rb') as source:
                encoded = source.read(131073)
            if len(encoded) > 131072:
                raise ValueError('capture metadata exceeds 128 KiB')
            metadata = json.loads(encoded)
            if type(metadata) is not dict:
                raise ValueError('capture metadata is not an object')
            provenance = _capture_provenance(metadata)
            if metadata.get('completed') is False:
                diagnostics['capture_incomplete'] += 1
            claimed = metadata.get('raw_sha256')
            if claimed is not None and claimed != digest.hexdigest():
                diagnostics['capture_hash_mismatch'] += 1
        except (OSError, ValueError, RecursionError):
            diagnostics['capture_metadata_invalid'] += 1
    if frames == 0:
        limitations.append('No accepted v2 frames found; this command does not decode the separate v1 lane.')
    sessions = tuple({'session_id': ident, 'session': state.session, 'build': state.build,
                      'metadata_current': state.metadata_replay_current, 'event_count': event_counts[ident]}
                     for ident, state in states.items())
    return DecodedCapture(str(raw), digest.hexdigest(), consumed, frames, sessions, tuple(events),
                          tuple(panics), tuple(losses), tuple(triggers), dict(sorted(diagnostics.items())),
                          sum(s.sequence_gaps for s in states.values()), sum(s.record_gaps for s in states.values()),
                          incomplete, tuple(limitations), provenance)

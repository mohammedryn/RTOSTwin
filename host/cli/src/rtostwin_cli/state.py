"""Atomic v2 host session and bounded metadata reassembly."""
from dataclasses import dataclass, field
import struct
import hashlib
import time
import zlib
from .wire import DecodeLimits, _event_valid, validate_payload
from .schedule import ScheduleReconstruction


@dataclass(frozen=True)
class ApplyResult:
    accepted: bool
    issue: str | None = None


@dataclass
class SessionState:
    limits: DecodeLimits = field(default_factory=DecodeLimits)
    clock: object = time.monotonic
    session_id: int | None = None
    session: dict | None = None
    build: dict | None = None
    objects: dict | None = None
    health: dict | None = None
    panic: dict | None = None
    events: tuple = ()
    trigger: tuple | None = None
    loss: tuple | None = None
    sequence_gaps: int = 0
    record_gaps: int = 0
    errors: dict = field(default_factory=dict)
    schedule: ScheduleReconstruction = field(default_factory=ScheduleReconstruction)
    intervals_current: bool = False
    clock_valid: bool = False
    _sequence: int | None = None
    _record_sequence: int | None = None
    _last_timestamp: int | None = None
    _context_trusted: bool = False
    _health_anchor: bool = False
    _health_session_fresh: bool = False
    _health_build_fresh: bool = False
    _health_map_fresh: bool = False
    _health_context_replays: dict = field(default_factory=dict)
    _build_incompatible: bool = False
    _partial: dict = field(default_factory=dict)
    _completed: dict = field(default_factory=dict)

    @property
    def baseline_current(self):
        return not self._build_incompatible and self.session is not None and self.build is not None and self.objects is not None

    @property
    def clock_context_current(self):
        return self._context_trusted and self.session is not None and self.clock_valid

    @property
    def metadata_replay_current(self):
        return (self.baseline_current and self._context_trusted and self._health_session_fresh and
                self._health_build_fresh and self._health_map_fresh)

    def object_label(self, ident):
        obj = (self.objects or {}).get(ident)
        return (obj['name'] or 'unknown') if obj is not None else 'unknown'

    def _invalidate(self):
        self.intervals_current = False
        self.schedule.invalidate()
        self._health_anchor = False
        self._health_session_fresh = False
        # No transaction spanning a context break can establish fresh evidence.
        self._partial.clear()
        self._health_context_replays.clear()
        self._health_build_fresh = self._health_map_fresh = False
        self.health = None
        self._record_sequence = None
        self._last_timestamp = None

    def _health_metadata_fresh(self, subtype):
        if self._context_trusted and self._health_session_fresh and self.session is not None:
            if subtype == 1: self._health_build_fresh = True
            elif subtype == 2: self._health_map_fresh = True

    def _error(self, issue):
        self._context_trusted = False
        self.errors[issue] = self.errors.get(issue, 0) + 1
        self._invalidate()
        return ApplyResult(False, issue)

    def reconnect(self):
        self.session_id = self.session = self.build = self.objects = self.panic = self.loss = self.trigger = None
        self.events = ()
        self.schedule.reset()
        self.clock_valid = False
        self._context_trusted = False
        self._build_incompatible = False
        self._sequence = None
        self._partial.clear(); self._completed.clear(); self._invalidate()

    def advance_time(self, now=None):
        now = self.clock() if now is None else now
        expired = [k for k, v in self._partial.items() if now - v['time'] >= self.limits.transaction_timeout_seconds]
        for k in expired: del self._partial[k]
        if expired: self._error('timeout')
        return len(expired)


def _body(kind, subtype, data, limits, session):
    if kind == 2 and subtype == 1:
        if len(data) != 60: raise ValueError()
        fw, sdk, fingerprint, word, endian, schema = struct.unpack('<20s32sIBBH', data)
        if word != 4 or endian not in (1, 2) or schema not in (1, 2): raise ValueError()
        if session is not None:
            cap = session['capabilities']
            if bool(cap & 0x100) != bool(any(fw)) or bool(cap & 0x200) != bool(any(sdk)): raise ValueError()
        return dict(firmware_id=fw.hex() if any(fw) else 'unknown', sdk_id=sdk.hex() if any(sdk) else 'unknown', fingerprint=fingerprint, endian=endian, record_schema=schema)
    if kind == 2:
        if len(data) < 2: raise ValueError()
        count, = struct.unpack_from('<H', data)
        if count > limits.max_objects: raise ValueError()
        pos = 2; result = {}
        for _ in range(count):
            if pos + 12 > len(data): raise ValueError()
            ident, generation, objkind, size, flags = struct.unpack_from('<IIBBH', data, pos); pos += 12
            if not ident or not generation or ident in result or objkind not in range(1, 6) or size > 31 or flags or pos + size > len(data): raise ValueError()
            name = data[pos:pos + size]; pos += size
            if b'\0' in name: raise ValueError()
            result[ident] = dict(generation=generation, kind=objkind, name=name.decode('utf-8'))
        if pos != len(data): raise ValueError()
        return result
    if kind == 4:
        if len(data) < 24: raise ValueError()
        validity, free, minimum, elapsed, idle, count, reserved = struct.unpack_from('<IIIIIHH', data)
        if validity & ~15 or reserved or count > limits.max_objects or len(data) != 24 + count * 16: raise ValueError()
        if not validity & 1 and (free or minimum) or not validity & 2 and (elapsed or idle) or validity & 2 and (not elapsed or idle > elapsed): raise ValueError()
        tasks = {}; 
        for ident, generation, stack, runtime in struct.iter_unpack('<IIII', data[24:]):
            if not ident or not generation or (ident, generation) in tasks or (not validity & 4 and stack) or (not validity & 8 and runtime): raise ValueError()
            tasks[ident, generation] = (stack if validity & 4 else None, runtime if validity & 8 else None)
        return dict(validity=validity, heap_free=free if validity & 1 else None, heap_min=minimum if validity & 1 else None, cpu=(elapsed-idle)/elapsed if validity & 2 else None, tasks=tasks)
    if kind == 7:
        if len(data) != 256 or data[:4] != b'RTPC' or data[252:] != b'COMT' or struct.unpack_from('<HH', data, 4) != (1, 256) or zlib.crc32(data[4:248]) != struct.unpack_from('<I', data, 248)[0]: raise ValueError()
        flags, = struct.unpack_from('<I', data, 36); validity, = struct.unpack_from('<I', data, 52)
        count, reserved = struct.unpack_from('<HH', data, 136)
        if flags or validity & ~0x3ffff or count > 4 or reserved or (not validity & (1 << 17) and count): raise ValueError()
        if not validity & 128 and any(data[8:28]): raise ValueError()
        stamp, = struct.unpack_from('<Q', data, 40)
        if (not validity & (1 << 16) and stamp != 0xffffffffffffffff) or (validity & (1 << 16) and stamp == 0xffffffffffffffff): raise ValueError()
        for bit, start, end in [(1,56,60),(2,60,64),(3,64,68),(0,68,100),(6,132,136),(4,240,244),(5,244,248)]:
            if not validity & (1 << bit) and any(data[start:end]): raise ValueError()
        for bit in range(8):
            if not validity & (1 << (8+bit)) and any(data[100+4*bit:104+4*bit]): raise ValueError()
        for i in range(4):
            slot = data[140+24*i:164+24*i]
            if i < count:
                if not _event_valid(struct.unpack('<QIHHII', slot)): raise ValueError()
            elif any(slot): raise ValueError()
        return dict(raw=data, validity=validity, timestamp=stamp if validity & (1 << 16) else None)
    raise ValueError()



def _known_event_objects(objects, event):
    _, _, ident, _, a, b = event
    objects = objects or {}

    def matches(object_id, kind, generation=None):
        obj = objects.get(object_id)
        return obj is not None and obj['kind'] == kind and (generation is None or obj['generation'] == generation)

    if ident in (0x1000, 0x1001, 0x1002, 0x1003, 0x1004):
        return matches(a, 1, b)
    if ident in (0x3000, 0x3001, 0x3002):
        return matches(a, 3) and matches(b, 1)
    if ident in (0x3010, 0x3011):
        return matches(a, 2) and matches(b, 1)
    return True

def apply_frame(state, frame):
    state.advance_time()
    if frame.issue: return state._error(frame.issue)
    if not validate_payload(frame.type, frame.payload, frame.timestamp, state.limits): return state._error('semantic')
    if state.session_id != frame.session_id:
        state.reconnect(); state.session_id = frame.session_id
    if state._sequence is not None and frame.sequence != (state._sequence + 1) & 0xffffffff:
        state.sequence_gaps += 1; state._context_trusted = False; state._invalidate()
    state._sequence = frame.sequence
    p = frame.payload
    if frame.type == 1:
        schema, cap, epoch, freq, resolution, cats, records, capacity, reason = struct.unpack('<HHIIIIHHI', p)
        new = dict(capabilities=cap, epoch=epoch, frequency_hz=freq, resolution_ticks=resolution, categories=cats, record_capacity=records, frame_capacity=capacity, reason=reason)
        if state.build is not None and (bool(cap & 0x100) != (state.build['firmware_id'] != 'unknown') or bool(cap & 0x200) != (state.build['sdk_id'] != 'unknown')):
            return state._error('semantic')
        if not state._context_trusted or (state.session and (state.session['epoch'], state.clock_valid, state.session['frequency_hz'], state.session['resolution_ticks']) != (epoch, bool(cap & 0x400), freq, resolution)):
            state._invalidate()
        state.session = new; state.clock_valid = bool(cap & 0x400); state._context_trusted = True; state._health_session_fresh = True
    elif frame.type in (2, 4, 7):
        schema, subtype, reserved, tx, index, count, total = struct.unpack_from('<HBBIHHI', p)
        key = (frame.type, subtype, tx); data = p[16:]
        lane = (frame.type, subtype)
        done = state._completed.get(lane)
        if done is not None and tx < done['transaction']:
            state._partial.pop(key, None)
            return state._error('stale_transaction')
        if done is not None and tx == done['transaction']:
            digest = hashlib.sha256(data).digest()
            if (count, total) != (done['count'], done['total']) or done['chunks'].get(index) != digest: return state._error('transaction_conflict')
            if frame.type == 2 and subtype in (1, 2) and state._context_trusted and state._health_session_fresh and state.session is not None:
                seen = state._health_context_replays.setdefault(lane, set())
                seen.add(index)
                if len(seen) == count:
                    state._health_metadata_fresh(subtype)
                    del state._health_context_replays[lane]
            return ApplyResult(True)
        entry = state._partial.get(key)
        if entry is None:
            if len(state._partial) >= state.limits.max_transactions: return state._error('transaction_limit')
            entry = dict(count=count, total=total, chunks={}, size=0, time=state.clock()); state._partial[key] = entry
        if (count, total) != (entry['count'], entry['total']) or (index in entry['chunks'] and entry['chunks'][index] != data):
            del state._partial[key]; return state._error('transaction_conflict')
        if index not in entry['chunks']:
            if entry['size'] + len(data) > total:
                del state._partial[key]; return state._error('transaction_length')
            entry['chunks'][index] = data; entry['size'] += len(data)
        if len(entry['chunks']) == count:
            del state._partial[key]
            if entry['size'] != total: return state._error('transaction_length')
            body = b''.join(entry['chunks'][i] for i in range(count))
            try: value = _body(frame.type, subtype, body, state.limits, state.session)
            except (ValueError, UnicodeDecodeError, struct.error): return state._error('semantic')
            if frame.type == 2 and subtype == 1 and state.build is not None and state.build != value:
                state._build_incompatible = True; return state._error('build_changed')
            if frame.type == 2 and subtype == 2 and state.objects is not None and state.objects != value:
                session_fresh = state._health_session_fresh
                state._invalidate()
                state._health_session_fresh = session_fresh
            if frame.type == 2:
                if subtype == 1: state.build = value
                else: state.objects = value
                state._health_metadata_fresh(subtype)
            elif frame.type == 4:
                matches = all(
                    (obj := (state.objects or {}).get(ident)) is not None
                    and obj['kind'] == 1 and obj['generation'] == generation
                    for ident, generation in value['tasks']
                )
                trusted = (state.baseline_current and state.clock_valid and state._context_trusted and matches
                           and state._health_session_fresh and state._health_build_fresh and state._health_map_fresh)
                healthy = trusted and value['cpu'] is not None
                if not (healthy and state._health_anchor): value['cpu'] = None
                state._health_anchor = healthy
                state.health = value if trusted else None
            else: state.panic = value
            state._health_context_replays.pop(lane, None)
            state._completed[lane] = dict(transaction=tx, count=count, total=total, chunks={i: hashlib.sha256(chunk).digest() for i, chunk in entry['chunks'].items()})
            for old in list(state._partial):
                if old[:2] == lane and old[2] < tx: del state._partial[old]
    elif frame.type == 3:
        schema = struct.unpack_from('<H', p, 2)[0]
        if state.build is not None and state.build['record_schema'] != schema:
            return state._error('record_schema_mismatch')
        events = tuple(struct.iter_unpack('<QIHHII', p[4:]))
        for event in events:
            stamp, seq, ident, flags, a, b = event
            if state._record_sequence is not None and seq != (state._record_sequence + 1) & 0xffffffff:
                state.record_gaps += 1; state._invalidate()
            if state._last_timestamp is not None and stamp < state._last_timestamp: state._invalidate()
            if not _known_event_objects(state.objects, event):
                state._invalidate()
                continue
            if ident == 0x4000:
                state._invalidate(); state.clock_valid = False
            elif state.baseline_current and state.clock_valid and state._context_trusted and state._record_sequence is not None and state._last_timestamp is not None:
                state.intervals_current = True
            if state.baseline_current and state.clock_valid and state._context_trusted:
                state.schedule.apply(event)
            state._record_sequence = seq; state._last_timestamp = stamp
        state.events = events
    elif frame.type == 5:
        values = struct.unpack('<HHIIIII', p)
        if state.loss is None or any(a > b for a,b in zip(values[2:6], state.loss[2:6])): state._invalidate()
        state.loss = values
    else: state.trigger = struct.unpack('<HHIIHHHH', p)
    return ApplyResult(True)

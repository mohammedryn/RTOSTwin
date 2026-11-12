"""Bounded, incremental v2 framing. V1 remains a separate parser lane."""
from dataclasses import dataclass
import binascii
import struct


@dataclass(frozen=True)
class DecodeLimits:
    max_frame_bytes: int = 512
    max_body_bytes: int = 65536
    max_chunks: int = 256
    max_transactions: int = 4
    max_objects: int = 256
    transaction_timeout_seconds: float = 2.0

    def __post_init__(self):
        if not 54 <= self.max_frame_bytes <= 65535 or min(self.max_body_bytes, self.max_chunks, self.max_transactions, self.max_objects, self.transaction_timeout_seconds) <= 0:
            raise ValueError('invalid decode limits')


@dataclass(frozen=True)
class DecodedFrame:
    type: int = 0
    session_id: int = 0
    sequence: int = 0
    timestamp: int = 0
    payload: bytes = b''
    issue: str | None = None


def _event_valid(event, schema=1):
    ts, seq, ident, flags, a, b = event
    ids = {0x1000, 0x1001, 0x1002, 0x2000, 0x2001, 0x3000, 0x3001, 0x3002, 0x3010, 0x3011, 0x4000, 0x4001, 0x4002}
    if schema == 2: ids.update((0x1003, 0x1004))
    return (ts != 0xffffffffffffffff and not flags & ~1 and (ident in ids or ident >= 0x8000)
            and (ident not in (0x2000, 0x2001) or (a <= 65535 and b >= 1)))


def validate_payload(kind, payload, timestamp, limits):
    try:
        if kind == 1:
            if len(payload) != 28: return False
            schema, cap, epoch, freq, resolution, cats, records, frame, reason = struct.unpack('<HHIIIIHHI', payload)
            return (schema == 1 and not cap & ~0x71f and bool(cap & 3) and not cats & ~31 and records > 0 and frame >= 54
                    and ((bool(epoch and freq and resolution)) if cap & 0x400 else (freq == resolution == 0)))
        if kind in (2, 4, 7):
            if len(payload) <= 16: return False
            schema, subtype, reserved, tx, index, count, total = struct.unpack_from('<HBBIHHI', payload)
            if kind != 2 and subtype: return False
            if kind == 2 and subtype not in (1, 2): return False
            return (schema == 1 and reserved == 0 and tx > 0 and 0 < count <= limits.max_chunks and index < count
                    and count <= total <= limits.max_body_bytes and len(payload) - 16 <= total)
        if kind == 3:
            if len(payload) < 4: return False
            count, schema = struct.unpack_from('<HH', payload)
            if not count or schema not in (1, 2) or len(payload) != 4 + count * 24: return False
            events = list(struct.iter_unpack('<QIHHII', payload[4:]))
            return events[0][0] == timestamp and all(_event_valid(e, schema) for e in events)
        if kind == 5:
            if len(payload) != 24: return False
            schema, flags, *values = struct.unpack('<HHIIIII', payload)
            return schema == 1 and not flags & ~1 and (bool(flags & 1) or values[-1] == 0)
        if kind == 6:
            if len(payload) != 20: return False
            schema, state, reason, seq, pre, target, captured, reserved = struct.unpack('<HHIIHHHH', payload)
            return schema == 1 and state in (1, 2, 3, 4) and not reserved and captured <= target and (state != 1 or not any((reason, seq, pre, target, captured)))
    except (struct.error, ValueError):
        return False
    return False


def decode_stream(chunks, limits=DecodeLimits()):
    """Yield accepted frames and ordered diagnostics, retaining at most one frame."""
    buf = bytearray()
    def process(final=False):
        while buf:
            pos = buf.find(b'\xaa\x56')
            if pos < 0:
                if final:
                    if buf[-1:] == b'\xaa': yield DecodedFrame(issue='truncated')
                    buf.clear()
                elif buf[-1:] == b'\xaa':
                    del buf[:-1]
                else: buf.clear()
                return
            if pos: del buf[:pos]
            if len(buf) < 8:
                if final:
                    yield DecodedFrame(issue='truncated'); buf.clear()
                return
            version, kind, flags, header, length = struct.unpack_from('<BBBBH', buf, 2)
            if version != 2 or kind not in range(1, 8) or flags or header != 24 or length + 26 > limits.max_frame_bytes:
                yield DecodedFrame(issue='envelope'); del buf[0]; continue
            total = 26 + length
            if len(buf) < total:
                if final:
                    yield DecodedFrame(issue='truncated'); del buf[0]; continue
                return
            candidate = bytes(buf[:total])
            if binascii.crc_hqx(candidate[2:-2], 0xffff) != int.from_bytes(candidate[-2:], 'little'):
                yield DecodedFrame(issue='crc'); del buf[0]; continue
            session, sequence, stamp = struct.unpack_from('<IIQ', candidate, 8)
            payload = candidate[24:-2]
            if not validate_payload(kind, payload, stamp, limits):
                yield DecodedFrame(issue='semantic'); del buf[0]; continue
            del buf[:total]
            yield DecodedFrame(kind, session, sequence, stamp, payload)
    for chunk in chunks:
        view = memoryview(chunk).cast('B')
        offset = 0
        while offset < len(view):
            take = min(limits.max_frame_bytes - len(buf), len(view) - offset)
            buf.extend(view[offset:offset + take]); offset += take
            yield from process()
    yield from process(True)

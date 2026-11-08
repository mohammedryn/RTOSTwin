"""Small real v1 packet builders; expected values live in individual tests."""

import struct

from decoder import DecodedPacket, crc16_ccitt


def keyframe(sequence=1, timestamp=100, tasks=(("IDLE", 100),)):
    payload = struct.pack("<HIB", sequence, timestamp, len(tasks))
    for name, runtime in tasks:
        payload += name.encode("ascii").ljust(16, b"\0")
        payload += struct.pack("<BBHI", 1, 0, 32, runtime)
    payload += struct.pack("<IIB", 8000, 7680, 7)
    return DecodedPacket(2, sequence, timestamp, payload)


def delta(sequence, payload=b"", timestamp=200):
    return DecodedPacket(1, sequence, timestamp, payload)


def frame(packet):
    header = struct.pack("<BBHIH", 1, packet.packet_type, packet.sequence_num,
                         packet.timestamp_ticks, len(packet.payload))
    return b"\xaa\x55" + header + packet.payload + struct.pack(
        "<H", crc16_ccitt(header + packet.payload))

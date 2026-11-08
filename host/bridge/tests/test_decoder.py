import os
import sys
import struct

import pytest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from decoder import DecodedPacket, PacketDecoder, crc16_ccitt


def test_python_crc_matches_standard_vector():
    assert crc16_ccitt(b"123456789") == 0x29B1


def test_decoder_happy_path(valid_packet_bytes):
    decoder = PacketDecoder()
    packets = decoder.feed_bytes(valid_packet_bytes)

    assert len(packets) == 1
    packet = packets[0]
    assert isinstance(packet, DecodedPacket)
    assert packet.packet_type == 0x01
    assert packet.sequence_num == 0x1235
    assert packet.timestamp_ticks == 0x01020368
    assert packet.payload == bytes.fromhex("f5 20 1e 00 00 f7 0a")
    assert decoder.drop_count == 0


def test_decoder_incremental_bytes(valid_packet_bytes):
    decoder = PacketDecoder()

    for index in range(len(valid_packet_bytes) - 1):
        assert decoder.feed_byte(valid_packet_bytes[index]) is None

    final_result = decoder.feed_byte(valid_packet_bytes[-1])
    assert final_result is not None
    assert final_result.sequence_num == 0x1235


def test_decoder_crc_failure(corrupted_packet_bytes):
    decoder = PacketDecoder()

    packets = decoder.feed_bytes(corrupted_packet_bytes)

    assert len(packets) == 0
    assert decoder.drop_count == 1


def test_decoder_sequence_gap(valid_packet_bytes):
    decoder = PacketDecoder()

    decoder.feed_bytes(valid_packet_bytes)
    assert decoder.sequence_gap_count == 0

    gap_data = bytearray(valid_packet_bytes)
    gap_data[4] = 0x37
    gap_data[5] = 0x12
    new_crc = crc16_ccitt(gap_data[2:-2])
    gap_data[-2] = new_crc & 0xFF
    gap_data[-1] = (new_crc >> 8) & 0xFF

    decoder.feed_bytes(bytes(gap_data))
    assert decoder.sequence_gap_count == 1


def test_decoder_resync_after_garbage(valid_packet_bytes):
    decoder = PacketDecoder()

    garbage = b"\x12\x34\xAA\xAA\x56"
    packets = decoder.feed_bytes(garbage + valid_packet_bytes)

    assert len(packets) == 1
    assert packets[0].sequence_num == 0x1235


@pytest.mark.parametrize("advertised_length", [499, 65535])
def test_oversize_rejected_before_buffer_growth(advertised_length, valid_packet_bytes):
    decoder = PacketDecoder()
    header = b"\xaa\x55" + struct.pack("<BBHIH", 1, 1, 10, 100, advertised_length)
    assert decoder.feed_bytes(header) == []
    assert decoder.drop_count == 1
    for _ in range(600):
        decoder.feed_byte(0)
        assert len(decoder._payload_buffer) <= 498
    assert len(decoder.feed_bytes(valid_packet_bytes)) == 1


def test_maximum_device_info_frame_and_next_frame(valid_packet_bytes):
    payload = bytes(498)
    header = struct.pack("<BBHIH", 1, 3, 10, 100, len(payload))
    frame = b"\xaa\x55" + header + payload + struct.pack("<H", crc16_ccitt(header + payload))
    packets = PacketDecoder().feed_bytes(frame + valid_packet_bytes)
    assert [packet.packet_type for packet in packets] == [3, 1]
    assert packets[0].payload == payload


@pytest.mark.parametrize("version, packet_type", [(2, 1), (1, 255)])
def test_invalid_header_is_counted_and_recovers(version, packet_type, valid_packet_bytes):
    decoder = PacketDecoder()
    header = b"\xaa\x55" + struct.pack("<BBHIH", version, packet_type, 10, 100, 0)
    assert len(decoder.feed_bytes(header + valid_packet_bytes)) == 1
    assert decoder.drop_count == 1


def test_truncated_candidate_preserves_next_keyframe(valid_keyframe_packet_bytes):
    decoder = PacketDecoder()
    truncated = b"\xaa\x55" + struct.pack("<BBHIH", 1, 1, 0, 0, 40) + b"\x00" * 5
    packets = decoder.feed_bytes(truncated + valid_keyframe_packet_bytes)
    assert len(packets) == 1
    assert packets[0].packet_type == 2
    assert decoder.drop_count == 1


def test_crc_failure_recovers_multiple_embedded_frames(valid_keyframe_packet_bytes, valid_packet_bytes):
    payload = valid_keyframe_packet_bytes + valid_packet_bytes
    header = struct.pack("<BBHIH", 1, 3, 0, 0, len(payload))
    outer = b"\xaa\x55" + header + payload + struct.pack("<H", crc16_ccitt(header + payload) ^ 1)
    decoder = PacketDecoder()
    packets = decoder.feed_bytes(outer)
    assert [packet.packet_type for packet in packets] == [2, 1]
    assert all(packet.rejected_frames == 1 for packet in packets)


def test_valid_outer_frame_keeps_embedded_sync_as_payload(valid_keyframe_packet_bytes):
    payload = valid_keyframe_packet_bytes
    header = struct.pack("<BBHIH", 1, 3, 0, 0, len(payload))
    outer = b"\xaa\x55" + header + payload + struct.pack("<H", crc16_ccitt(header + payload))
    packets = PacketDecoder().feed_bytes(outer)
    assert len(packets) == 1
    assert packets[0].packet_type == 3
    assert packets[0].payload == payload

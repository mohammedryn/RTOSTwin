import os
import struct
import sys
from copy import deepcopy

import pytest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from decoder import DecodedPacket
from state_manager import StateManager
from wire_helpers import delta, frame, keyframe


def test_state_manager_ignores_delta_until_keyframe() -> None:
    manager = StateManager()

    delta_packet = DecodedPacket(
        packet_type=0x01,
        sequence_num=0x1235,
        timestamp_ticks=0x01020368,
        payload=bytes.fromhex("f5 20 1e 00 00 f7 0a"),
    )

    state = manager.update(delta_packet)

    assert manager.has_baseline is False
    assert state.packet_count == 1
    assert state.heap_free_bytes == 0
    assert state.tasks == {}


def test_state_manager_applies_keyframe_then_delta(keyframe_payload_bytes: bytes) -> None:
    manager = StateManager()

    keyframe_packet = DecodedPacket(
        packet_type=0x02,
        sequence_num=0x1234,
        timestamp_ticks=0x01020304,
        payload=keyframe_payload_bytes,
    )

    keyframe_state = manager.update(keyframe_packet)

    assert manager.has_baseline is True
    assert keyframe_state.timestamp_ticks == 0x01020304
    assert keyframe_state.heap_free_bytes == 8_000
    assert keyframe_state.heap_min_ever_bytes == 7_680
    assert keyframe_state.cpu_utilization_pct == 7
    assert keyframe_state.tasks[0].name == "IDLE"
    assert keyframe_state.tasks[0].state == 1
    assert keyframe_state.tasks[0].runtime_ticks == 100

    delta_payload = (
        bytes([0xF5]) + struct.pack("<I", 7_712)
        + bytes([0xF7, 10])
        + bytes([0x01, 2])
        + bytes([0x04]) + struct.pack("<I", 150)
    )
    delta_packet = DecodedPacket(
        packet_type=0x01,
        sequence_num=0x1235,
        timestamp_ticks=0x01020368,
        payload=delta_payload,
    )

    delta_state = manager.update(delta_packet)

    assert delta_state.timestamp_ticks == 0x01020368
    assert delta_state.heap_free_bytes == 7_712
    assert delta_state.cpu_utilization_pct == 10
    assert delta_state.tasks[0].state == 2
    assert delta_state.tasks[0].runtime_ticks == 150
    assert delta_state.packet_count == 2


@pytest.mark.parametrize("invalid_suffix", [b"\x08", b"\xf1\x01", b"\x05\x00",
                                           b"\x14\x01\x00\x00\x00", b"\x03\x01"])
def test_delta_invalid_tag_is_atomic(invalid_suffix):
    manager = StateManager()
    before = deepcopy(manager.update(keyframe()))
    # A valid mutation followed by an invalid, absent-task or truncated entry.
    after = manager.update(delta(2, b"\xf5" + struct.pack("<I", 1234) + invalid_suffix))
    assert after.heap_free_bytes == before.heap_free_bytes
    assert after.tasks == before.tasks
    assert after.timestamp_ticks == before.timestamp_ticks


@pytest.mark.parametrize("payload", [b"\xf7\x10\xf7\x20", b"\x01\x02\x01\x03"])
def test_duplicate_delta_field_rejected(payload):
    manager = StateManager()
    before = deepcopy(manager.update(keyframe()))
    after = manager.update(delta(2, payload))
    assert after.cpu_utilization_pct == before.cpu_utilization_pct
    assert after.tasks == before.tasks
    assert after.timestamp_ticks == before.timestamp_ticks


def test_historical_16_task_keyframe_accepted():
    from decoder import PacketDecoder

    packet = keyframe(tasks=tuple((f"task{i}", i) for i in range(16)))
    decoded, = PacketDecoder().feed_bytes(frame(packet))
    manager = StateManager()
    state = manager.update(decoded)
    assert manager.has_baseline
    assert len(state.tasks) == 16
    assert state.tasks[15].name == "task15"
    assert state.tasks[15].runtime_ticks == 15


def test_gap_waits_for_keyframe():
    manager = StateManager()
    manager.update(keyframe())
    state = manager.update(delta(3, b"\xf7\x40"))
    assert not manager.has_baseline
    assert not state.is_current
    assert state.cpu_utilization_pct == 7
    state = manager.update(delta(4, b"\xf7\x50"))
    assert state.cpu_utilization_pct == 7
    recovered = manager.update(keyframe(5))
    assert manager.has_baseline and recovered.is_current
    assert manager.update(delta(6, b"\xf7\x20")).cpu_utilization_pct == 32


@pytest.mark.parametrize("next_sequence", [1, 0, 65535])
def test_duplicate_or_backward_delta_invalidates(next_sequence):
    manager = StateManager()
    manager.update(keyframe(1))
    state = manager.update(delta(next_sequence, b"\xf7\x40"))
    assert not manager.has_baseline
    assert state.cpu_utilization_pct == 7


def test_sequence_wrap_is_contiguous():
    manager = StateManager()
    manager.update(keyframe(65535))
    state = manager.update(delta(0, b"\xf7\x20"))
    assert manager.has_baseline
    assert state.cpu_utilization_pct == 32
    assert state.drop_count == 0


def test_malformed_delta_requires_keyframe():
    manager = StateManager()
    manager.update(keyframe())
    manager.update(delta(2, b"\x00"))
    assert not manager.has_baseline
    state = manager.update(delta(3, b"\xf7\x40"))
    assert state.cpu_utilization_pct == 7
    assert not state.is_current


def test_reconnect_resets_state():
    from device_registry import DeviceRegistry

    registry = DeviceRegistry()
    old = registry.get_or_create("COM3")
    old.update(keyframe())
    registry.remove("COM3")
    new = registry.get_or_create("COM3")
    state = new.update(delta(2, b"\xf7\x40"))
    assert not state.is_current
    assert not new.has_baseline
    assert state.tasks == {}
    assert state.heap_free_bytes == 0


def test_interval_share_wrap_and_turnover():
    manager = StateManager()
    first = manager.update(keyframe(65535, 0xFFFFFFF0,
                                   (("worker", 0xFFFFFFF0), ("IDLE", 1000))))
    assert first.task_runtime_shares == {}
    state = manager.update(delta(0, b"\x04" + struct.pack("<I", 16)
                                 + b"\x14" + struct.pack("<I", 1096), timestamp=16))
    # Worker increment 32 across wrap; IDLE increment 96: shares 1/4 and 3/4.
    assert state.task_runtime_shares == {0: 0.25, 1: 0.75}
    replacement = manager.update(keyframe(1, 32, (("new-worker", 10),)))
    assert replacement.task_runtime_shares == {}
    next_state = manager.update(delta(2, b"\x04" + struct.pack("<I", 30), timestamp=48))
    assert next_state.task_runtime_shares == {0: 1.0}
    manager.record_drop()
    assert manager.current_state.task_runtime_shares == {}


@pytest.mark.parametrize("timestamp, runtime", [(100, 110), (99, 110), (200, 0), (200, 100)])
def test_ambiguous_or_zero_interval_omits_share(timestamp, runtime):
    manager = StateManager()
    manager.update(keyframe())
    state = manager.update(delta(2, b"\x04" + struct.pack("<I", runtime), timestamp=timestamp))
    assert state.task_runtime_shares == {}


@pytest.mark.parametrize("payload_offset, wire_format, mismatch", [(0, "<H", 99), (2, "<I", 999)])
def test_keyframe_header_mismatch_is_atomic(payload_offset, wire_format, mismatch):
    manager = StateManager()
    before = deepcopy(manager.update(keyframe()))
    packet = keyframe(2, 200, (("replacement", 900),))
    payload = bytearray(packet.payload)
    struct.pack_into(wire_format, payload, payload_offset, mismatch)
    packet.payload = bytes(payload)
    after = manager.update(packet)
    assert after.tasks == before.tasks
    assert after.timestamp_ticks == before.timestamp_ticks
    assert not after.is_current
    assert not manager.has_baseline

"""
state_manager.py
----------------
Reconstructs the full per-device system state from decoded packets.
"""

from dataclasses import dataclass, field
import struct
import time
from typing import Dict, Optional

from decoder import DecodedPacket, TaskSnapshot

WF_TYPE_DELTA = 0x01
WF_TYPE_KEYFRAME = 0x02

FIELD_TASK_STATE = 0x01
FIELD_TASK_PRIO = 0x02
FIELD_TASK_STACK = 0x03
FIELD_TASK_RUNTIME = 0x04
FIELD_HEAP_FREE = 0x05
FIELD_HEAP_MIN = 0x06
FIELD_CPU_UTIL = 0x07

MAX_TASKS = 16
TASK_NAME_LEN = 16


@dataclass
class DeviceState:
    timestamp_ticks: int = 0
    heap_free_bytes: int = 0
    heap_min_ever_bytes: int = 0
    cpu_utilization_pct: int = 0
    tasks: Dict[int, TaskSnapshot] = field(default_factory=dict)
    packet_count: int = 0
    drop_count: int = 0
    last_seen_s: float = 0.0
    is_current: bool = True
    task_runtime_shares: Dict[int, float] = field(default_factory=dict)


def _parse_keyframe_payload(payload: bytes) -> Optional[DeviceState]:
    header_size = 7
    task_size = 24
    memory_size = 9

    if len(payload) < (header_size + memory_size):
        return None

    sequence_num, timestamp_ticks, task_count = struct.unpack_from("<HIB", payload, 0)
    del sequence_num

    if task_count > MAX_TASKS:
        return None

    expected_len = header_size + (task_count * task_size) + memory_size
    if len(payload) != expected_len:
        return None

    offset = header_size
    tasks: Dict[int, TaskSnapshot] = {}

    for index in range(task_count):
        name_bytes = payload[offset : offset + TASK_NAME_LEN]
        name = name_bytes.rstrip(b"\x00").decode("ascii", errors="replace")
        state, priority, stack_hwm_words, runtime_ticks = struct.unpack_from(
            "<BBHI", payload, offset + TASK_NAME_LEN
        )
        tasks[index] = TaskSnapshot(
            name=name,
            state=state,
            priority=priority,
            stack_hwm_words=stack_hwm_words,
            runtime_ticks=runtime_ticks,
        )
        offset += task_size

    heap_free_bytes, heap_min_ever_bytes, cpu_utilization_pct = struct.unpack_from(
        "<IIB", payload, offset
    )

    return DeviceState(
        timestamp_ticks=timestamp_ticks,
        heap_free_bytes=heap_free_bytes,
        heap_min_ever_bytes=heap_min_ever_bytes,
        cpu_utilization_pct=cpu_utilization_pct,
        tasks=tasks,
    )


def _apply_delta_payload(payload: bytes, state: DeviceState) -> bool:
    """Validate every entry before committing any telemetry mutation."""
    task_fields = {
        FIELD_TASK_STATE: ("state", "<B", 1),
        FIELD_TASK_PRIO: ("priority", "<B", 1),
        FIELD_TASK_STACK: ("stack_hwm_words", "<H", 2),
        FIELD_TASK_RUNTIME: ("runtime_ticks", "<I", 4),
    }
    system_fields = {
        FIELD_HEAP_FREE: ("heap_free_bytes", "<I", 4),
        FIELD_HEAP_MIN: ("heap_min_ever_bytes", "<I", 4),
        FIELD_CPU_UTIL: ("cpu_utilization_pct", "<B", 1),
    }
    updates = []
    seen = set()
    index = 0
    while index < len(payload):
        tag = payload[index]
        index += 1

        task_idx = (tag >> 4) & 0x0F
        field_id = tag & 0x0F

        fields = system_fields if task_idx == 0x0F else task_fields
        target = state if task_idx == 0x0F else state.tasks.get(task_idx)
        if tag in seen or field_id not in fields or target is None:
            return False
        attribute, wire_format, width = fields[field_id]
        if index + width > len(payload):
            return False
        seen.add(tag)
        updates.append((target, attribute, struct.unpack_from(wire_format, payload, index)[0]))
        index += width

    for target, attribute, value in updates:
        setattr(target, attribute, value)
    return True


class StateManager:
    def __init__(self) -> None:
        self._state: DeviceState = DeviceState(is_current=False)
        self._has_keyframe = False
        self._last_sequence: Optional[int] = None
        self.last_update_applied = False
        self._decoder_rejections = 0

    def update(self, packet: DecodedPacket) -> DeviceState:
        self.last_update_applied = False
        self._state.packet_count += 1
        self._state.last_seen_s = time.monotonic()
        self.observe_decoder_rejections(packet.rejected_frames)
        if (self._last_sequence is not None
                and packet.sequence_num != ((self._last_sequence + 1) & 0xFFFF)):
            self.record_drop()
        self._last_sequence = packet.sequence_num

        if packet.packet_type == WF_TYPE_KEYFRAME:
            parsed = _parse_keyframe_payload(packet.payload)
            if (parsed is not None
                    and struct.unpack_from("<HI", packet.payload) ==
                    (packet.sequence_num, packet.timestamp_ticks)):
                packet_count = self._state.packet_count
                drop_count = self._state.drop_count
                self._state = parsed
                self._state.packet_count = packet_count
                self._state.drop_count = drop_count
                self._state.last_seen_s = time.monotonic()
                self._has_keyframe = True
                self.last_update_applied = True
            else:
                self.record_drop()
        elif packet.packet_type == WF_TYPE_DELTA and self._has_keyframe:
            previous_time = self._state.timestamp_ticks
            previous_runtime = {index: task.runtime_ticks for index, task in self._state.tasks.items()}
            if _apply_delta_payload(packet.payload, self._state):
                elapsed = (packet.timestamp_ticks - previous_time) & 0xFFFFFFFF
                increments = {
                    index: (task.runtime_ticks - previous_runtime[index]) & 0xFFFFFFFF
                    for index, task in self._state.tasks.items()
                }
                total_runtime = sum(increments.values())
                self._state.task_runtime_shares = {}
                # The half-range rule rejects ambiguous resets/backward samples.
                # Frequencies are absent in v1: these are observed runtime shares.
                if (0 < elapsed < 0x80000000 and total_runtime > 0
                        and all(value < 0x80000000 for value in increments.values())):
                    self._state.task_runtime_shares = {
                        index: value / total_runtime for index, value in increments.items()
                    }
                self._state.timestamp_ticks = packet.timestamp_ticks
                self.last_update_applied = True
            else:
                self.record_drop()

        return self._state

    def record_drop(self, count: int = 1) -> None:
        """Invalidate telemetry until a keyframe; count observed loss events."""
        self._state.drop_count += count
        self._state.is_current = False
        self._state.task_runtime_shares = {}
        self._has_keyframe = False

    def observe_decoder_rejections(self, total: int) -> bool:
        """Consume a decoder's monotonic rejection count exactly once."""
        if total <= self._decoder_rejections:
            return False
        self.record_drop(total - self._decoder_rejections)
        self._decoder_rejections = total
        return True

    @property
    def current_state(self) -> DeviceState:
        return self._state

    @property
    def has_baseline(self) -> bool:
        return self._has_keyframe

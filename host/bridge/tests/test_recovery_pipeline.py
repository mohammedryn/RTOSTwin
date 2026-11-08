import struct
import time
import pytest

from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from prometheus_client import CollectorRegistry
from prometheus_client.parser import text_string_to_metric_families

from decoder import PacketDecoder
from device_registry import DeviceRegistry
from main import handle_packets
from oom_analyzer import OOMAnalyzer
from otlp_exporter import OTLPExporter
from prometheus_exporter import PrometheusExporter
from wire_helpers import delta, frame, keyframe


# Frozen docs/protocol/v1.md vectors, including their literal CRC bytes.
FROZEN_KEYFRAME = bytes.fromhex(
    "aa 55 01 02 34 12 04 03 02 01 28 00 "
    "34 12 04 03 02 01 01 49 44 4c 45 00 00 00 00 00 00 00 00 00 00 00 00 "
    "00 00 20 00 64 00 00 00 40 1f 00 00 00 1e 00 00 07 96 85"
)
FROZEN_DELTA = bytes.fromhex("aa 55 01 01 35 12 68 03 02 01 07 00 f5 20 1e 00 00 f7 0a 36 2d")
FROZEN_CORRUPT = bytes.fromhex("aa 55 01 01 35 12 68 03 02 01 07 00 f5 20 1e 00 00 f7 0a 36 d2")


def current_samples(prom):
    return [sample for family in text_string_to_metric_families(prom.render_metrics().decode())
            for sample in family.samples if not sample.name.startswith("rtos_telemetry_")]


def process(raw, decoder, registry, prom, oom, otlp=None):
    return handle_packets("board", decoder.feed_bytes(raw), decoder, registry,
                          prom, otlp, oom, otlp is not None)


def test_crc_loss_retires_even_without_decoded_packet():
    decoder, registry = PacketDecoder(), DeviceRegistry()
    prom = PrometheusExporter(registry=CollectorRegistry())
    oom = OOMAnalyzer()
    otlp = OTLPExporter(metric_reader=InMemoryMetricReader())
    try:
        process(frame(keyframe()), decoder, registry, prom, oom, otlp)
        start = time.monotonic()
        for timestamp in range(1, 31):
            oom.add_sample(start + timestamp, 8000 - timestamp * 100)
        assert oom.get_projection_seconds() > 0
        corrupted = bytearray(frame(delta(2, b"\xf7\x40")))
        corrupted[-1] ^= 0xFF
        assert process(corrupted, decoder, registry, prom, oom, otlp) == 0
        assert current_samples(prom) == []
        assert list(otlp._observe_heap_free(None)) == []
        assert not registry.get_or_create("board").has_baseline
        assert oom.get_projection_seconds() == -1
        process(frame(delta(3, b"\xf7\x30")), decoder, registry, prom, oom, otlp)
        assert current_samples(prom) == []
        process(frame(keyframe(4)), decoder, registry, prom, oom, otlp)
        assert registry.get_or_create("board").has_baseline
        assert current_samples(prom)
    finally:
        otlp.shutdown()


def test_batched_gap_is_applied_at_its_packet_boundary():
    decoder, registry = PacketDecoder(), DeviceRegistry()
    prom = PrometheusExporter(registry=CollectorRegistry())
    oom = OOMAnalyzer()
    raw = frame(keyframe(1)) + frame(delta(2, b"\xf7\x20")) + frame(delta(4, b"\xf7\x40"))
    assert process(raw, decoder, registry, prom, oom) == 3
    state = registry.get_state("board")
    # The contiguous delta applied, but the gap delta did not.
    assert state.cpu_utilization_pct == 32
    assert not state.is_current
    assert state.drop_count == 1
    assert current_samples(prom) == []


def test_rejection_before_keyframe_does_not_invalidate_recovered_batch():
    decoder, registry = PacketDecoder(), DeviceRegistry()
    prom = PrometheusExporter(registry=CollectorRegistry())
    oom = OOMAnalyzer()
    bad_header = b"\xaa\x55" + struct.pack("<BBHIH", 1, 1, 0, 0, 65535)
    process(bad_header + frame(keyframe(1)) + frame(delta(2, b"\xf7\x20")),
            decoder, registry, prom, oom)
    assert registry.get_state("board").cpu_utilization_pct == 32
    assert registry.get_state("board").is_current
    assert registry.get_state("board").drop_count == 1


def test_reserved_device_info_does_not_add_fresh_oom_sample():
    from decoder import DecodedPacket

    decoder, registry = PacketDecoder(), DeviceRegistry()
    prom = PrometheusExporter(registry=CollectorRegistry())
    oom = OOMAnalyzer()
    process(frame(keyframe()), decoder, registry, prom, oom)
    before = list(oom._history)
    process(frame(DecodedPacket(3, 2, 200, b"reserved")), decoder, registry, prom, oom)
    assert list(oom._history) == before


@pytest.mark.parametrize("chunk_size", [1, 7, 54, 512])
@pytest.mark.parametrize("with_loss", [False, True])
def test_fixed_raw_replay_across_read_boundaries(chunk_size, with_loss):
    decoder, registry = PacketDecoder(), DeviceRegistry()
    prom = PrometheusExporter(registry=CollectorRegistry())
    oom = OOMAnalyzer()
    raw = FROZEN_KEYFRAME + FROZEN_DELTA
    if with_loss:
        raw = FROZEN_KEYFRAME + FROZEN_CORRUPT + FROZEN_DELTA + raw
    for offset in range(0, len(raw), chunk_size):
        process(raw[offset:offset + chunk_size], decoder, registry, prom, oom)
    state = registry.get_state("board")
    assert state.is_current
    assert state.heap_free_bytes == 7712
    assert state.cpu_utilization_pct == 10
    assert state.tasks[0].name == "IDLE"
    assert state.tasks[0].runtime_ticks == 100
    assert state.packet_count == (4 if with_loss else 2)
    assert decoder.drop_count == (1 if with_loss else 0)
    assert current_samples(prom)

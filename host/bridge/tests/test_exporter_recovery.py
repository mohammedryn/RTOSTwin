import struct

import pytest
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from prometheus_client import CollectorRegistry
from prometheus_client.parser import text_string_to_metric_families

from otlp_exporter import OTLPExporter
from prometheus_exporter import PrometheusExporter
from state_manager import StateManager
from wire_helpers import delta, keyframe


@pytest.fixture(params=["prometheus", "otlp"])
def exporter(request):
    if request.param == "prometheus":
        instance = PrometheusExporter(registry=CollectorRegistry())

        def samples():
            return [(sample.name, sample.labels, sample.value)
                    for family in text_string_to_metric_families(instance.render_metrics().decode())
                    for sample in family.samples]

        yield instance.update_metrics, samples
    else:
        reader = InMemoryMetricReader()
        instance = OTLPExporter(metric_reader=reader)

        def samples():
            data = reader.get_metrics_data()
            return [] if data is None else [
                (metric.name.replace(".", "_"), dict(point.attributes), point.value)
                for resource in data.resource_metrics for scope in resource.scope_metrics
                if scope.scope.name == "rtostwin.bridge"
                for metric in scope.metrics for point in metric.data.data_points]

        try:
            yield instance.export_metrics, samples
        finally:
            instance.shutdown()


def test_task_removal_retires_labels(exporter):
    update, samples = exporter
    manager = StateManager()
    update("board", manager.update(keyframe(tasks=(("gone", 100), ("stays", 200)))))
    assert any(labels.get("task_name") == "gone" for _, labels, _ in samples())
    update("board", manager.update(keyframe(2, tasks=(("stays", 250),))))
    current = samples()
    assert not any(labels.get("task_name") == "gone" for _, labels, _ in current)
    assert any(labels.get("task_name") == "stays" for _, labels, _ in current)


def test_loss_retires_current_values(exporter):
    update, samples = exporter
    manager = StateManager()
    update("board", manager.update(keyframe()))
    manager.record_drop()
    update("board", manager.current_state)
    current = samples()
    assert not any(name.startswith(("rtos_task_", "rtos_heap_", "rtos_cpu_"))
                   for name, _, _ in current)
    assert any(name == "rtos_telemetry_packet_loss_ratio" for name, _, _ in current)


def test_exported_share_is_interval_only(exporter):
    update, samples = exporter
    manager = StateManager()
    update("board", manager.update(keyframe(tasks=(("worker", 10000), ("IDLE", 100)))))
    assert not any(name == "rtos_task_cpu_ratio" for name, _, _ in samples())
    payload = b"\x04" + struct.pack("<I", 10010) + b"\x14" + struct.pack("<I", 130)
    update("board", manager.update(delta(2, payload)))
    shares = {labels["task_name"]: value for name, labels, value in samples()
              if name == "rtos_task_cpu_ratio"}
    assert shares == {"worker": 0.25, "IDLE": 0.75}


def test_duplicate_names_have_distinct_slot_labels(exporter):
    update, samples = exporter
    manager = StateManager()
    update("board", manager.update(keyframe(tasks=(("same", 100), ("same", 200)))))
    slots = {labels.get("task_index") for name, labels, _ in samples()
             if name in ("rtos_task_stack_watermark_bytes", "rtos_task_stack_watermark")}
    assert slots == {"0", "1"}


def test_loss_event_fraction_is_bounded(exporter):
    update, samples = exporter
    manager = StateManager()
    manager.update(keyframe())
    manager.record_drop(3)
    update("board", manager.current_state)
    value, = [value for name, _, value in samples() if name == "rtos_telemetry_packet_loss_ratio"]
    assert value == 0.75

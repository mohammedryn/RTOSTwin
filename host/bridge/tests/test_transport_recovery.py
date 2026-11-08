"""Read-loop tests replace only the external serial and HTTP boundaries."""

import serial
from prometheus_client import CollectorRegistry

import main
import prometheus_exporter
from decoder import PacketDecoder
from device_registry import DeviceRegistry
from oom_analyzer import OOMAnalyzer
from prometheus_exporter import PrometheusExporter
from test_recovery_pipeline import current_samples
from wire_helpers import delta, frame, keyframe


class ScriptedTransport:
    def __init__(self, actions):
        self.actions = iter(actions)
        self.closed = False

    def read(self, size):
        action = next(self.actions)
        if callable(action):
            return action()
        if isinstance(action, BaseException):
            raise action
        return action

    def close(self):
        self.closed = True


def install_components(monkeypatch):
    registry = DeviceRegistry()
    prom = PrometheusExporter(registry=CollectorRegistry())
    oom = OOMAnalyzer()
    monkeypatch.setattr(main, "DeviceRegistry", lambda: registry)
    monkeypatch.setattr(main, "PrometheusExporter", lambda **kwargs: prom)
    monkeypatch.setattr(main, "OOMAnalyzer", lambda **kwargs: oom)
    monkeypatch.setattr(main, "OTLP_ENABLED", False)
    monkeypatch.setattr(prometheus_exporter, "start_http_server", lambda *args, **kwargs: None)
    monkeypatch.setattr(main.time, "sleep", lambda duration: None)
    return registry, prom, oom


def test_serial_reconnect_clears_decoder_baseline_metrics_and_history(monkeypatch):
    registry, prom, oom = install_components(monkeypatch)
    observed = []

    def after_reconnect():
        assert registry.get_state("board") is None
        assert current_samples(prom) == []
        assert oom.rolling_minimum_bytes == 0
        observed.append("reset")
        return frame(delta(2, b"\xf7\x40"))

    def before_keyframe():
        assert not registry.get_or_create("board").has_baseline
        assert current_samples(prom) == []
        observed.append("waited")
        return frame(keyframe(1))

    def after_keyframe():
        assert registry.get_or_create("board").has_baseline
        assert registry.get_state("board").drop_count == 1  # new-session backward seq
        assert current_samples(prom)
        observed.append("recovered")
        raise KeyboardInterrupt

    first = ScriptedTransport([frame(keyframe()), b"\xaa\x55\x01", serial.SerialException("unplugged")])
    second = ScriptedTransport([after_reconnect, before_keyframe, after_keyframe])
    opens = iter([first, serial.SerialException("still unplugged"), second])

    def open_transport(port, baud):
        result = next(opens)
        if isinstance(result, BaseException):
            raise result
        return result

    monkeypatch.setattr(main, "_open_transport", open_transport)
    main.run_bridge("COM3", 115200, "board")
    assert observed == ["reset", "waited", "recovered"]
    assert first.closed and second.closed
    assert current_samples(prom) == []


def test_idle_timeout_retires_device_before_deltas_resume(monkeypatch):
    registry, prom, oom = install_components(monkeypatch)
    clock = {"now": 100.0}
    monkeypatch.setattr(main.time, "monotonic", lambda: clock["now"])
    observed = []

    def expire():
        clock["now"] += 31
        return b""

    def after_timeout():
        assert registry.get_state("board") is None
        assert current_samples(prom) == []
        assert oom.rolling_minimum_bytes == 0
        observed.append("retired")
        return frame(delta(2, b"\xf7\x40"))

    def stop():
        assert not registry.get_or_create("board").has_baseline
        assert current_samples(prom) == []
        raise KeyboardInterrupt

    transport = ScriptedTransport([frame(keyframe()), expire, after_timeout, stop])
    monkeypatch.setattr(main, "_open_transport", lambda *args: transport)
    main.run_bridge("COM3", 115200, "board")
    assert observed == ["retired"]
    assert transport.closed


def test_decoder_reset_drops_partial_frame_and_sequence_history():
    decoder = PacketDecoder()
    decoder.feed_bytes(frame(keyframe(42)) + b"\xaa\x55\x01")
    decoder.reset()
    packets = decoder.feed_bytes(frame(keyframe(1)))
    assert len(packets) == 1
    assert decoder.sequence_gap_count == 0
    assert decoder.drop_count == 0

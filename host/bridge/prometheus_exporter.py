"""
prometheus_exporter.py
-----------------------
Serves an HTTP endpoint at /metrics for Prometheus to scrape.

All 8 required RTOS metrics from TECH_SPEC.md §4.3 are implemented.
The HTTP server runs in a background thread (started by prometheus_client
automatically) so it does not block the bridge loop.
"""

import logging
from typing import Dict

from prometheus_client import CollectorRegistry, Gauge, generate_latest, start_http_server

from state_manager import DeviceState

logger = logging.getLogger(__name__)

_STATE_NAMES: Dict[int, str] = {
    0: "running",
    1: "ready",
    2: "blocked",
    3: "suspended",
    4: "deleted",
}


class PrometheusExporter:
    """Wrap the Prometheus registry, gauges, and optional HTTP server."""

    def __init__(self, port: int = 8000, registry: CollectorRegistry | None = None) -> None:
        self._port = port
        self._started = False
        self._registry = registry or CollectorRegistry()
        self._task_labels = {}

        self._task_state = Gauge(
            "rtos_task_state",
            "1 if the task is currently in the labelled state, 0 otherwise",
            ["device_id", "task_name", "task_index", "state"],
            registry=self._registry,
        )
        self._task_stack_watermark = Gauge(
            "rtos_task_stack_watermark_bytes",
            "Stack high-watermark: bytes remaining before stack overflow",
            ["device_id", "task_name", "task_index"],
            registry=self._registry,
        )
        self._task_cpu_ratio = Gauge(
            "rtos_task_cpu_ratio",
            "Share of observed task runtime increments in a contiguous interval",
            ["device_id", "task_name", "task_index"],
            registry=self._registry,
        )
        self._heap_free = Gauge(
            "rtos_heap_free_bytes",
            "Current free heap in bytes (xPortGetFreeHeapSize)",
            ["device_id"],
            registry=self._registry,
        )
        self._heap_min_ever = Gauge(
            "rtos_heap_min_ever_bytes",
            "Lowest free heap ever observed (xPortGetMinimumEverFreeHeapSize)",
            ["device_id"],
            registry=self._registry,
        )
        self._heap_oom_projection = Gauge(
            "rtos_heap_oom_projection_seconds",
            "Projected seconds until heap OOM. -1 means no leak detected.",
            ["device_id"],
            registry=self._registry,
        )
        self._cpu_utilization = Gauge(
            "rtos_cpu_utilization_ratio",
            "Total system CPU utilization as a fraction 0.0-1.0",
            ["device_id"],
            registry=self._registry,
        )
        self._packet_loss = Gauge(
            "rtos_telemetry_packet_loss_ratio",
            "Observed loss events / (decoded packets + loss events); not exact packet loss",
            ["device_id"],
            registry=self._registry,
        )

    def start(self) -> None:
        """Start the HTTP server once."""
        if not self._started:
            start_http_server(self._port, addr="0.0.0.0", registry=self._registry)
            self._started = True
            logger.info("[prometheus] Metrics server started on port %d", self._port)

    def render_metrics(self) -> bytes:
        """Render the current metrics snapshot in Prometheus exposition format."""
        return generate_latest(self._registry)

    def update_metrics(
        self,
        device_id: str,
        state: DeviceState,
        oom_projection_seconds: float = -1.0,
    ) -> None:
        """Push the latest DeviceState into all Prometheus gauges."""
        self.remove_device(device_id)
        total = state.packet_count + state.drop_count
        loss_ratio = (state.drop_count / total) if total > 0 else 0.0
        self._packet_loss.labels(device_id=device_id).set(loss_ratio)
        if not state.is_current:
            return

        self._heap_free.labels(device_id=device_id).set(state.heap_free_bytes)
        self._heap_min_ever.labels(device_id=device_id).set(state.heap_min_ever_bytes)
        self._heap_oom_projection.labels(device_id=device_id).set(oom_projection_seconds)
        self._cpu_utilization.labels(device_id=device_id).set(
            state.cpu_utilization_pct / 100.0
        )

        self._task_labels[device_id] = set()
        for index, task in state.tasks.items():
            task_name = task.name if task.name else "unknown"
            task_index = str(index)
            self._task_labels[device_id].add((task_name, task_index))

            for state_id, state_label in _STATE_NAMES.items():
                self._task_state.labels(
                    device_id=device_id,
                    task_name=task_name,
                    task_index=task_index,
                    state=state_label,
                ).set(1 if task.state == state_id else 0)

            self._task_stack_watermark.labels(
                device_id=device_id,
                task_name=task_name,
                task_index=task_index,
            ).set(task.stack_hwm_words * 4)

            if index in state.task_runtime_shares:
                self._task_cpu_ratio.labels(
                    device_id=device_id,
                    task_name=task_name,
                    task_index=task_index,
                ).set(state.task_runtime_shares[index])

    def remove_device(self, device_id: str) -> None:
        """Retire current samples, including every previous task label."""
        for name, index in self._task_labels.pop(device_id, set()):
            for state_label in _STATE_NAMES.values():
                self._task_state.remove(device_id, name, index, state_label)
            self._task_stack_watermark.remove(device_id, name, index)
            self._task_cpu_ratio.remove(device_id, name, index)
        for gauge in (self._heap_free, self._heap_min_ever, self._heap_oom_projection,
                      self._cpu_utilization, self._packet_loss):
            gauge.remove(device_id)

"""
main.py
-------
Entry point for the RTOSTwin Python Bridge.

Wires together the decoder, state manager, Prometheus exporter, optional OTLP
exporter, and OOM analyzer into a single read loop. Reads from a serial port
(real MCU) or stdin (piped from mock_device.py for testing).
"""

import argparse
import logging
import sys
import time
from typing import Iterable, Optional

import serial

from config import (
    DEFAULT_BAUD_RATE,
    DEFAULT_SERIAL_PORT,
    OOM_MIN_R_SQUARED,
    OOM_ROLLING_MIN_THRESHOLD,
    OOM_WINDOW_SIZE,
    OTLP_ENABLED,
    PROMETHEUS_PORT,
    TOTAL_HEAP_BYTES,
)
from decoder import DecodedPacket, PacketDecoder
from device_registry import DeviceRegistry
from oom_analyzer import OOMAnalyzer
from otlp_exporter import OTLPExporter
from prometheus_exporter import PrometheusExporter

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("bridge.main")


def _open_transport(port: str, baud: int):
    """Open the byte source and return an object with a .read(n) method."""
    if port.lower() == "stdin":
        logger.info("[main] Reading from stdin (mock device mode)")
        return sys.stdin.buffer

    try:
        transport = serial.Serial(port, baud, timeout=0.5)
        logger.info("[main] Opened serial port %s @ %d baud", port, baud)
        return transport
    except serial.SerialException as exc:
        logger.error("[main] Cannot open port %s: %s", port, exc)
        raise


def handle_packets(
    device_id: str,
    packets: Iterable[DecodedPacket],
    decoder: PacketDecoder,
    registry: DeviceRegistry,
    prom: PrometheusExporter,
    otlp: Optional[OTLPExporter],
    oom: OOMAnalyzer,
    otlp_enabled: bool,
) -> int:
    """Apply decoded packets to device state and fan out exporter updates."""
    processed = 0
    manager = registry.get_or_create(device_id)

    for packet in packets:
        processed += 1
        previous_drops = manager.current_state.drop_count
        state = manager.update(packet)
        if state.drop_count != previous_drops or packet.packet_type == 0x02:
            oom.reset()

        if not state.is_current:
            prom.update_metrics(device_id, state)
            if otlp_enabled and otlp is not None:
                otlp.export_metrics(device_id, state)
            continue
        if not manager.last_update_applied:
            continue

        now_s = time.monotonic_ns() / 1_000_000_000.0
        oom.add_sample(timestamp_s=now_s, heap_free_bytes=state.heap_free_bytes)
        oom_seconds = oom.get_projection_seconds()

        if oom_seconds > 0:
            logger.warning(
                "[oom] LEAK DETECTED on %s - OOM in %.1f seconds",
                device_id,
                oom_seconds,
            )

        prom.update_metrics(device_id, state, oom_seconds)
        if otlp_enabled and otlp is not None:
            otlp.export_metrics(device_id, state, oom_seconds)

    # A rejected frame at the end of a read emits no packet. It still retires
    # current metrics immediately, even when the entire read was corrupted.
    if manager.observe_decoder_rejections(decoder.drop_count):
        oom.reset()
        prom.update_metrics(device_id, manager.current_state)
        if otlp_enabled and otlp is not None:
            otlp.export_metrics(device_id, manager.current_state)

    return processed


def run_bridge(port: str, baud: int, device_id: Optional[str] = None) -> None:
    """Main loop: read bytes, decode packets, update state, and push metrics."""
    dev_id = device_id or port

    transport = None
    decoder = PacketDecoder()
    registry = DeviceRegistry()
    prom = PrometheusExporter(port=PROMETHEUS_PORT)
    otlp = OTLPExporter() if OTLP_ENABLED else None
    oom = OOMAnalyzer(
        window_size=OOM_WINDOW_SIZE,
        min_r_squared=OOM_MIN_R_SQUARED,
        rolling_min_threshold=OOM_ROLLING_MIN_THRESHOLD,
        total_heap_bytes=TOTAL_HEAP_BYTES,
    )

    prom.start()
    logger.info("[main] Prometheus metrics at http://localhost:%d/metrics", PROMETHEUS_PORT)
    logger.info("[main] OTLP export %s", "enabled" if OTLP_ENABLED else "disabled")
    logger.info("[main] Bridge running. Press Ctrl-C to stop.")

    total_packets = 0
    last_log_time = time.monotonic()
    log_interval_s = 10.0

    def retire_connection() -> None:
        registry.remove(dev_id)
        prom.remove_device(dev_id)
        if otlp is not None:
            otlp.remove_device(dev_id)
        decoder.reset()
        oom.reset()

    def close_transport() -> None:
        if transport is not None and port.lower() != "stdin":
            try:
                transport.close()
            except (serial.SerialException, OSError) as exc:
                logger.warning("[main] Closing disconnected port: %s", exc)

    try:
        while True:
            if transport is None:
                try:
                    transport = _open_transport(port, baud)
                except (serial.SerialException, OSError):
                    time.sleep(0.5)
                    continue
            try:
                raw = transport.read(256)
            except (serial.SerialException, OSError) as exc:
                retire_connection()
                close_transport()
                transport = None
                if port.lower() == "stdin":
                    raise
                logger.warning("[main] Connection lost; waiting to reopen %s: %s", port, exc)
                time.sleep(0.5)
                continue

            if dev_id in registry.purge_offline_devices():
                retire_connection()
            if not raw:
                if port.lower() == "stdin":
                    break
                time.sleep(0.01)
                continue

            packets = decoder.feed_bytes(raw)
            total_packets += handle_packets(
                device_id=dev_id,
                packets=packets,
                decoder=decoder,
                registry=registry,
                prom=prom,
                otlp=otlp,
                oom=oom,
                otlp_enabled=OTLP_ENABLED,
            )

            now = time.monotonic()
            if now - last_log_time >= log_interval_s:
                logger.info(
                    "[main] %d packets received | drops=%d | seq_gaps=%d",
                    total_packets,
                    decoder.drop_count,
                    decoder.sequence_gap_count,
                )
                last_log_time = now

    except KeyboardInterrupt:
        logger.info("[main] Stopped by user.")
    except Exception as exc:
        logger.exception("[main] Unhandled error: %s", exc)
        raise
    finally:
        retire_connection()
        close_transport()
        if otlp is not None:
            otlp.shutdown()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="RTOSTwin Python Bridge - decodes RTOS telemetry and feeds Prometheus + OTLP"
    )
    parser.add_argument(
        "--port",
        default=DEFAULT_SERIAL_PORT,
        help='Serial port (e.g. COM3 or /dev/ttyUSB0) or "stdin" for mock device',
    )
    parser.add_argument(
        "--baud",
        type=int,
        default=DEFAULT_BAUD_RATE,
        help="Baud rate (default 115200)",
    )
    parser.add_argument(
        "--device-id",
        default=None,
        help="Override device identifier (default: port name)",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity",
    )

    args = parser.parse_args()
    logging.getLogger().setLevel(args.log_level)

    run_bridge(port=args.port, baud=args.baud, device_id=args.device_id)


if __name__ == "__main__":
    main()

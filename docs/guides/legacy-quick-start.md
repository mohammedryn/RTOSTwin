# Compatibility quick start

Run commands from the repository root. Install tools and bridge dependencies using the [dependency guide](dependencies.md).

## Verify the software

```text
python tools/run_legacy_tests.py
python -m pytest host/bridge/tests -q -p no:cacheprovider
python tools/check_repository.py
```

## Run a binary-safe mock demonstration

```text
python host/bridge/manual_integration_demo.py
```

The launcher resolves its scripts relative to its own location and connects native subprocess byte streams. This avoids text transcoding by shell pipelines. It runs until interrupted and exposes metrics at `http://localhost:8000/metrics`. A recording exporter in a unit test does not establish connectivity to a real OTLP collector.

## Connect an existing instrumented board

```text
python host/bridge/main.py --port COM11 --baud 115200 --device-id nucleo-f401re
```

Replace COM11 with the actual serial device (for example `/dev/ttyACM0` on Linux). This command assumes compatible firmware is already installed; it neither builds nor flashes firmware. The historical `RTOSTwinF401RE_clean` project is not included as a complete reproducible board project. See the [STM32 integration guide](embed_rtostwin_in_stm32.md).

## Optional metrics deployment

Use the [metrics integration guide](../../integrations/metrics/README.md). Compose runs Prometheus/Grafana, not the bridge or an OTLP collector. OTLP remains opt-in through the existing `RTOSTWIN_ENABLE_OTLP` and endpoint environment settings.

The [known-issue boundary](../architecture/compatibility-baseline.md) applies to current output. Historical hardware results remain in the [hardware report](../reports/hardware_validation_2026-05-10.md); they are not fresh P0 hardware measurements.

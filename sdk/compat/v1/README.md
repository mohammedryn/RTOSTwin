# RTOSTwin v1 compatibility implementation

This is the sole active copy of the existing FreeRTOS/STM32 telemetry agent. Structural migration preserves its API, default values and wire behavior. It is not the new portable SDK.

- Public lifecycle API: `include/rtostwin.h`
- Application-copy template: `config/rtostwin_config_template.h`
- Existing defaults: `config/default/rtostwin_config.h`
- [Firmware source/include list and integration](../../../docs/guides/embed_rtostwin_in_stm32.md)
- [Frozen wire contract](../../../docs/protocol/v1.md)
- [Known issues and evidence boundary](../../../docs/architecture/compatibility-baseline.md)

Application configuration must precede the defaults on include paths. `rtostwin.c` owns the lifecycle and telemetry task; `main.c` is a conditional compatibility shim. Native tests live under `tests/legacy_c/` at the repository root. Hardware and FreeRTOS headers remain application dependencies.

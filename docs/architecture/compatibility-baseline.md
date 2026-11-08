# Compatibility baseline and evidence boundary

P0 relocates the existing implementation while preserving its C statements, API, configuration values and protocol bytes. Current source is under `sdk/compat/v1/` and `host/bridge/`. This is structural verification, not certification of the intended portable SDK.

The [2026-11-06 architecture review](../reports/Architecture_Context_2026-11-06.md) records the source/evidence reading before migration. Its former paths resolve through the [migration map](repository-migration.md).

The following remain A1 work: elapsed/interval CPU semantics; the 16-task keyframe versus 15-index delta mismatch; immutable DMA buffer ownership; acceptance versus encoder-history advancement; bounded/atomic parsing; sequence-loss and reconnect recovery; exporter lifecycle cleanup; and complete measurement attribution. P0 updates audit source/object paths but does not establish a linked footprint or prove allocation behavior.

The native snapshot/lifecycle/profiler suites use mocks. The bridge smoke test uses a recording OTLP exporter. Neither proves actual DMA, hardware timing, a collector, retention or fleet support. Existing board evidence is historical and remains byte-preserved. The complete external firmware project is not a tracked dependency.

The new no-required-heap/task portable API, v2 events, CLI packaging, profiles, RTT/SPI/uplink adapters, flight recorder and hardware-definition generator remain unimplemented until their own tasks and gates pass. No new hardware, performance or universal support claim is made by the cleanup.

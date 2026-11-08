# Optional metrics integration

The existing Python bridge exports Prometheus metrics and optional OTLP. This deployment provides Prometheus/Grafana and is independent of native SDK testing.

From the repository root, with Docker Compose available:

```text
docker compose -f integrations/metrics/compose.yml config --quiet
docker compose -f integrations/metrics/compose.yml up -d
```

Start the bridge separately using the [quick start](../../docs/guides/legacy-quick-start.md). Prometheus scrapes the host bridge on port 8000. Grafana is on port 3000 and Prometheus on port 9090. The configuration retains the existing local anonymous Grafana administration settings; it is the historical local-development deployment.

The single canonical dashboard is `grafana/provisioning/dashboards/rtostwin_dashboard.json`. Compose-relative mounts, datasource UID, queries, labels, image versions and endpoints are preserved. No second dashboard copy is maintained.

```text
docker compose -f integrations/metrics/compose.yml down
```

This stack does not start the bridge or an OTLP collector. Current implementation labels remain `device_id`/`task_name`; the [experimental semantic proposal](../../docs/protocol/rtos_metrics.md) is not a claim that those proposed names are already emitted. Known metric correctness limitations are documented in the [compatibility boundary](../../docs/architecture/compatibility-baseline.md).

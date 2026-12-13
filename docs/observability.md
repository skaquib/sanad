# Observability

Three signals, all correlated by IDs, so you can go from "the dashboard is red" to
"this line of code" in a few clicks.

| Signal | Tool | Produced by | Use it to answer |
| --- | --- | --- | --- |
| **Metrics** | Prometheus → Grafana | `app/core/metrics.py`, `sanad_worker/metrics.py` | Is something wrong? How bad? Since when? |
| **Traces** | OpenTelemetry → Collector → Tempo | `app/core/telemetry.py` | Where is the time going for this request? |
| **Logs** | structlog JSON → Loki | `app/core/logging.py` | What exactly happened, with which values? |

## Correlation

- Every HTTP response carries `X-Request-ID`; every log line has `request_id`.
- With tracing on, every log line also has `trace_id`; Grafana links it to the trace in Tempo.
- Support asks the user for the "Reference" shown in the error message (it's the request id),
  then searches Loki for it.

## Local setup

```bash
make up-obs                       # Postgres, Redis, RabbitMQ, Keycloak + Prometheus, Grafana, Tempo, Loki
SANAD_OTEL_ENABLED=true make api  # API with tracing
open http://localhost:3001        # Grafana → Dashboards → Sanad → service overview
open http://localhost:9090/alerts # Prometheus alert states
```

## What we deliberately do NOT log

Tokens, passwords, full request bodies, email addresses in error logs. The collector also
drops `authorization` headers and SQL parameters (`attributes/scrub` processor) as a second
line of defence.

## Cardinality rules

Metric labels must have a small, fixed set of values: route template, method, status, priority.
**Never** user id, request id, tenant id or raw URL as a label. Those go in logs and traces.

See also: `slo.md` (targets and alerts), `oncall.md`, `runbooks/`.

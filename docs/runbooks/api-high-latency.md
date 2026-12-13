# Runbook: API latency above SLO

**Alert**: `SanadApiLatencyHigh` (p95 > 300 ms for 10 min)

## Triage

1. Grafana latency panel: is p50 also up (everything slow) or only p95/p99 (some requests slow)?
2. Tempo: search traces for `service.name=sanad-api` with `duration > 500ms`. Open one: the
   waterfall shows whether time is spent in Postgres, Redis, or Python.

## Common causes

| Trace shows | Cause | Fix |
| --- | --- | --- |
| Long `SELECT ... service_requests` span | Missing index or bad plan | `EXPLAIN (ANALYZE, BUFFERS)` the query; check `ix_requests_tenant_created` is used |
| Analytics spans slow | Cache cold or Redis down (`cache_get_failed` in logs) | Check Redis; KPIs fall back to DB by design |
| Waiting before the first DB span | Connection pool exhausted | Raise `SANAD_DB_POOL_SIZE` carefully, find the slow queries holding connections |
| Python time high, no I/O | CPU-bound work on the event loop | Move it to the worker; check CPU throttling (`kubectl top`) |

## Mitigate

Scale out (`kubectl scale`) or let the HPA do it. Check the HPA isn't at `maxReplicas`.

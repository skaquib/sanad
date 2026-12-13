# Runbook: outbox lag / worker down

**Alerts**: `SanadOutboxLagging` (oldest unpublished event > 60 s), `SanadWorkerDown`
**Impact**: the API still works, but the live dashboard, notifications and SLA breach events stop.

## Triage

```bash
kubectl -n sanad get pods -l app.kubernetes.io/name=sanad-worker
kubectl -n sanad logs deploy/sanad-worker --since=15m | grep -E "error|relay|outbox" | tail -50
```

How many events are waiting?

```sql
SELECT count(*), min(created_at), max(attempts)
FROM outbox_messages WHERE published_at IS NULL;
```

## Causes

| Evidence | Cause | Fix |
| --- | --- | --- |
| Worker pods CrashLoopBackOff | Bad config or deploy | Roll back worker image (Argo CD) |
| `outbox_publish_failed` + AMQP connection errors | RabbitMQ down or credentials rotated | Check the RabbitMQ pod/UI; fix the secret; worker reconnects by itself (`connect_robust`) |
| One row with high `attempts`, others piling up behind it | A poison payload the broker rejects | Inspect that row's payload; fix, or mark it published after copying it for analysis |
| Lag slowly growing, no errors | Throughput too low | Scale worker replicas (`SKIP LOCKED` makes this safe) or raise `SANAD_RELAY_BATCH_SIZE` |

## Recovery

No data is lost: events are durable in Postgres until published. Once the worker recovers,
it drains the backlog in order. Consumers are idempotent, so re-delivered events are harmless.

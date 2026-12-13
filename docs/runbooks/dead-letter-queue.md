# Runbook: messages in the dead-letter queue

**Alert**: `SanadDeadLetterQueueNotEmpty`
**Impact**: specific events were not processed (e.g. a notification wasn't sent).

## Inspect

RabbitMQ UI (`kubectl -n sanad port-forward svc/rabbitmq 15672`) → Queues → `sanad.dlq` →
"Get messages" (Ack mode: *Nack message requeue true*, so you only peek).

Or find the failure in logs by message id:
`{app="sanad-worker"} | json | event="message_failed_dead_lettered"`

## Decide

| Cause | Action |
| --- | --- |
| Bug in the consumer (exception in logs) | Fix + deploy, then replay |
| Downstream outage (e.g. SMTP gateway down) | Wait for recovery, then replay |
| Invalid / obsolete message | Document it in the ticket, then purge |

## Replay

Use the RabbitMQ **Shovel** plugin, or `rabbitmqadmin`, to move messages from `sanad.dlq` back
to the `sanad.events` exchange with their original routing key. Consumers dedupe by
`message_id`, so a replay never double-processes a message that did succeed.

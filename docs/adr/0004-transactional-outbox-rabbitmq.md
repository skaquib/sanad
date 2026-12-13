# ADR-0004: Transactional outbox + RabbitMQ for events

- **Status**: accepted
- **Date**: 2026-12-13

## Context

When a request is created or changes status, other parts of the system must react:
notifications, SLA tracking, live dashboard updates. We need this to be reliable.
Losing an event = a manager never sees a breach. Duplicates must be harmless.

The naive approach, "write DB then publish to broker", has a dual-write problem:
a crash between the two steps loses or invents events.

## Options considered

1. **Publish directly from the API after commit**: simple, but not atomic.
2. **Transactional outbox**: write the event row in the same DB transaction; a relay publishes it.
   At-least-once delivery, so consumers must be idempotent.
3. **CDC (Debezium) from the Postgres WAL**: powerful but adds Kafka Connect; heavy for air-gapped installs.

Broker options: **Kafka** (great for high-volume streams, heavier to operate),
**RabbitMQ** (simple, durable queues, easy on-prem), **NATS** (light, smaller ecosystem).

## Decision

Transactional outbox + **RabbitMQ** topic exchange `sanad.events`.
Consumers record `(message_id, consumer)` in `processed_messages` inside their own transaction
to make processing idempotent.

## Consequences

- Delivery is at-least-once; ordering is per-aggregate best effort. Consumers must not assume global order.
- Relay uses `FOR UPDATE SKIP LOCKED` so we can run more than one worker replica.
- Failed messages go to a dead-letter queue `sanad.dlq`, with an alert and a runbook.

# RFC-0001: Live dashboard updates

| | |
| --- | --- |
| Author(s) | Platform team |
| Status | **accepted** (implemented in phase 4 and phase 7) |

## 1. Context and problem

Managers refresh the dashboard manually to see new SLA breaches. During peak hours a
critical request can sit unnoticed for 15+ minutes. Target: changes visible in < 5 s.

## 2. Goals and non-goals

- Goal: KPI tiles and a live activity feed update within 5 s of a change, for all users of a tenant.
- Goal: works through the customer's reverse proxies and in air-gapped installs.
- Non-goal: collaborative editing / presence ("Aisha is viewing this request").

## 3. Proposal

```mermaid
flowchart LR
    api[API commit + outbox row] --> relay[worker relay] --> mq[[RabbitMQ<br/>sanad.events]]
    mq --> consumer[live-updates consumer] --> redis[(Redis pub/sub<br/>sanad:live:tenant)]
    redis --> sse1[API replica 1 /stream] --> b1[browsers]
    redis --> sse2[API replica 2 /stream] --> b2[browsers]
```

- Transport to the browser: **Server-Sent Events** via the BFF proxy.
- Fan-out across API replicas: **Redis pub/sub**, one channel per tenant.
- The browser refetches KPIs (cached 5 s) when an event arrives, throttled to one refetch per 2 s.

## 4. Alternatives considered

| Option | Why not |
| --- | --- |
| Polling every 5 s | 200 managers × 12 req/min = constant load on analytics queries, even when nothing changes |
| WebSockets | Two-way isn't needed; harder through customer proxies; needs sticky sessions or a separate gateway |
| Push from API directly to Redis on commit | Dual-write problem; events lost if Redis is down at commit time. Outbox already solves it |
| Postgres `LISTEN/NOTIFY` | Ties fan-out to DB connections (one per SSE client); doesn't scale past a few hundred clients |

## 5. Cross-cutting concerns

| Concern | Answer |
| --- | --- |
| Security | Stream requires auth (agent/manager); channel is per tenant; payload excludes internal fields (`to_live_event`) |
| Scale | One Redis subscription per connected browser per replica; 2,000 connections ≈ negligible Redis load |
| Reliability | If Redis is down, the stream pauses; the browser reconnects (`retry: 5000`); KPIs still refresh every 30 s |
| Observability | `sanad_messages_processed_total{consumer="live-updates"}`; SSE excluded from latency SLO |
| On-prem | Redis already a dependency; ingress needs `proxy-buffering: off` (in chart annotations) |

## 6. Decision

Accepted. See ADR-0004 (outbox) and `apps/web/src/hooks/useLiveEvents.ts`.

# Sanad architecture

> Status: accepted · Owner: platform team · Last reviewed: Phase 1

## 1. Problem

A government-style organisation receives **service requests** (permits, complaints,
maintenance, inquiries) from citizens and staff. Agents work on them. Each request has an
**SLA** (a deadline based on priority). Managers need a **live dashboard** showing volume,
backlog, and SLA breaches, in **English and Arabic**.

The product is sold two ways:

1. **Managed SaaS**: we run it on Kubernetes in the cloud, multi-tenant.
2. **On-prem / air-gapped**: the customer runs it on their own Kubernetes with **no internet**.

Every design choice below must work in both.

## 2. Quality goals (non-functional requirements)

| Goal | Target |
| --- | --- |
| Availability (API) | 99.9% monthly (SLO) |
| Latency | p95 < 300 ms for list/read endpoints |
| Dashboard data freshness | < 5 seconds via live events |
| Accessibility | WCAG 2.1 AA, full keyboard use, RTL correct |
| Security | OIDC login, role-based access, OWASP ASVS L2 basics |
| Operability | Every service exposes health, metrics, traces, structured logs |
| Portability | Zero runtime calls to the public internet |

## 3. System context (C4 level 1)

```mermaid
flowchart LR
    citizen[Citizen / staff<br/>raises requests]
    agent[Agent<br/>works requests]
    manager[Manager<br/>watches SLAs]
    sanad[(Sanad platform)]
    idp[Keycloak<br/>identity provider]
    smtp[Email / SMS gateway<br/>customer-provided]

    citizen --> sanad
    agent --> sanad
    manager --> sanad
    sanad --> idp
    sanad --> smtp
```

## 4. Containers (C4 level 2)

```mermaid
flowchart TB
    browser[Browser]
    subgraph k8s[Kubernetes namespace: sanad]
        web[web<br/>Next.js]
        api[api<br/>FastAPI async]
        worker[worker<br/>outbox relay + consumers]
    end
    pg[(PostgreSQL)]
    redis[(Redis)]
    mq[[RabbitMQ]]
    kc[Keycloak]
    otel[OpenTelemetry Collector]

    browser -->|HTTPS| web
    browser -->|OIDC login| kc
    web -->|REST + SSE, bearer JWT| api
    api --> pg
    api --> redis
    api -->|validates JWT via JWKS| kc
    worker --> pg
    worker --> mq
    api -->|subscribes to live events| redis
    worker -->|publishes live events| redis
    api -.->|traces/metrics| otel
    worker -.-> otel
```

### Responsibilities

- **web**: renders UI, handles OIDC login (Authorization Code + PKCE), calls the API with the
  user's access token. No business logic.
- **api**: the only writer of business data. Validates JWTs, enforces roles, applies SLA rules,
  writes the request **and** an outbox row in **one transaction**.
- **worker**: (1) *outbox relay* reads unpublished outbox rows and publishes them to RabbitMQ;
  (2) *consumers* react to events (notifications, SLA breach detection, live dashboard push).
- **PostgreSQL**: source of truth.
- **Redis**: read cache for analytics, rate-limit counters, pub/sub fan-out for live events.
- **RabbitMQ**: durable async messaging between services.
- **Keycloak**: users, roles, tokens. Runs inside the cluster, so it works air-gapped.

## 5. Key flows

### 5.1 Create a request

```mermaid
sequenceDiagram
    participant W as web
    participant A as api
    participant DB as PostgreSQL
    participant R as worker (relay)
    participant Q as RabbitMQ
    participant C as worker (consumer)

    W->>A: POST /api/v1/requests (Idempotency-Key)
    A->>DB: BEGIN; insert request; insert outbox(event); COMMIT
    A-->>W: 201 Created
    R->>DB: SELECT unpublished outbox FOR UPDATE SKIP LOCKED
    R->>Q: publish request.created
    R->>DB: mark published
    Q->>C: deliver request.created
    C->>DB: insert processed_messages (dedupe)
    C->>C: notify + push live event
```

Why the outbox? If the API wrote to the DB and then published to RabbitMQ directly, a crash
between the two would lose the event or publish an event for a rolled-back write.
The outbox makes "save + publish" atomic. See ADR-0004.

### 5.2 SLA breach detection

The worker runs a periodic job: find open requests where `sla_due_at < now()` and not yet
flagged, emit `request.sla_breached`. The dashboard updates live.

## 6. Cross-cutting concerns

| Concern | Approach |
| --- | --- |
| Multi-tenancy | `tenant_id` column on every business table, taken from the JWT. On-prem uses one tenant. |
| Auth | Keycloak OIDC. API validates JWT signature via cached JWKS. Roles: `requester`, `agent`, `manager`, `admin`. |
| Errors | RFC 9457 `application/problem+json` everywhere. |
| Idempotency | `Idempotency-Key` header on POST; consumers dedupe by message id. |
| Concurrency | Optimistic locking with a `version` column (HTTP 409 on conflict). |
| Pagination | Cursor-based (stable under inserts, no `OFFSET` scans). |
| Observability | OpenTelemetry traces, Prometheus metrics, JSON logs with `request_id` and `trace_id`. |
| i18n | All UI strings in message catalogs; layout uses CSS logical properties; `dir="rtl"` for Arabic. |
| Config | 12-factor: everything via environment variables, validated at startup. |

## 7. Deployment views

- **Local**: Docker Compose for dependencies, apps run on the host with hot reload.
- **SaaS**: EKS (Terraform), Helm chart, Argo CD syncing from Git (GitOps).
- **On-prem**: same Helm chart, `values-onprem.yaml`, images loaded from an offline bundle
  into the customer's private registry.

## 8. Decisions

See `docs/adr/`. Each significant choice has a short record with context, options, and consequences.

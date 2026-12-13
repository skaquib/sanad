# Data model

```mermaid
erDiagram
    SERVICE_REQUESTS ||--o{ REQUEST_EVENTS : "has timeline"
    SERVICE_REQUESTS {
        uuid id PK
        string tenant_id
        string reference "SR-2026-000123, unique per tenant"
        string title
        text description
        enum category "permit | complaint | maintenance | inquiry"
        enum priority "low | medium | high | critical"
        enum status "new | assigned | in_progress | on_hold | resolved | closed | cancelled"
        string requester_name
        string requester_email
        string assignee_id "Keycloak user id, nullable"
        string team
        timestamptz sla_due_at
        bool sla_breached
        timestamptz resolved_at
        int version "optimistic locking"
        timestamptz created_at
        timestamptz updated_at
    }
    REQUEST_EVENTS {
        uuid id PK
        uuid request_id FK
        string tenant_id
        string event_type
        string actor
        jsonb payload
        timestamptz created_at
    }
    OUTBOX_MESSAGES {
        uuid id PK
        string aggregate_type
        string aggregate_id
        string event_type
        jsonb payload
        int attempts
        timestamptz created_at
        timestamptz published_at "null until relayed"
    }
    PROCESSED_MESSAGES {
        uuid message_id PK
        string consumer PK
        timestamptz processed_at
    }
    IDEMPOTENCY_KEYS {
        string tenant_id PK
        string key PK
        string request_hash
        int status_code
        jsonb response_body
        timestamptz created_at
    }
```

## Design notes

**Why UUID primary keys?** They can be generated in the app, they don't leak volume
("you are customer #12"), and they merge safely across environments. The human-friendly
`reference` is a separate column.

**Why `tenant_id` on every table?** SaaS is multi-tenant. Every query filters by tenant.
The repository layer adds the filter, so a developer can't forget it.

**Why `version`?** Two agents editing the same request: the second save gets HTTP 409
instead of silently overwriting the first (optimistic concurrency control).

**Why store `sla_due_at` instead of computing it?** Because the SLA policy can change.
A request keeps the deadline that was promised when it was created.

**Why `request_events`?** Audit trail and timeline. Government customers require
"who changed what, when". Append-only.

## Status state machine

```mermaid
stateDiagram-v2
    [*] --> new
    new --> assigned
    new --> cancelled
    assigned --> in_progress
    assigned --> cancelled
    in_progress --> on_hold
    on_hold --> in_progress
    in_progress --> resolved
    resolved --> closed
    resolved --> in_progress: reopened
    closed --> [*]
    cancelled --> [*]
```

Allowed transitions live in one place (`app/domain/state_machine.py`) and are unit tested.

## SLA policy

| Priority | Resolve within |
| --- | --- |
| critical | 4 hours |
| high | 24 hours |
| medium | 72 hours |
| low | 120 hours |

## Indexes

| Index | Serves |
| --- | --- |
| `uq_requests_tenant_reference (tenant_id, reference)` | lookup by reference, uniqueness |
| `ix_requests_tenant_status_due (tenant_id, status, sla_due_at)` | backlog + breach detection |
| `ix_requests_tenant_created (tenant_id, created_at DESC, id DESC)` | cursor pagination |
| `ix_outbox_unpublished (created_at) WHERE published_at IS NULL` | partial index, relay polling |

## Migration rules

- Every schema change is an Alembic migration, reviewed in the PR.
- **Expand → migrate → contract**: add the new column (nullable), deploy code that writes both,
  backfill, then remove the old column in a later release. This keeps zero-downtime upgrades
  and lets on-prem customers skip versions safely.

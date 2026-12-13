# ADR-0003: PostgreSQL as the primary data store

- **Status**: accepted
- **Date**: 2026-12-13

## Context

Service requests are relational (requests, events, assignments), need transactions
(request + outbox in one commit), and need reporting queries. Must run on managed cloud
**and** on the customer's own servers.

## Options considered

1. **PostgreSQL**: ACID, JSONB for flexible payloads, partial indexes, `SKIP LOCKED` for
   queue-style polling. Available as RDS/Aurora and as a plain container/VM on-prem.
2. **MongoDB**: flexible schema, but multi-document transactions are heavier and
   relational reporting is harder.
3. **SQL Server / Oracle**: common in government, but licensing complicates on-prem delivery.

## Decision

PostgreSQL 16. RDS in SaaS. On-prem: customer-provided Postgres, or the bundled one for small installs.

## Consequences

- `FOR UPDATE SKIP LOCKED` lets several relay workers poll the outbox safely.
- We must manage migrations carefully (see data-model.md: expand → migrate → contract).

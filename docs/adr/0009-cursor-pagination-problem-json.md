# ADR-0009: Cursor pagination and RFC 9457 error format

- **Status**: accepted
- **Date**: 2026-12-13

## Context

Request lists grow to millions of rows. Dashboards poll and stream. Clients (our web app,
customer integrations) need predictable errors.

## Decision

- **Cursor pagination**: `?limit=50&cursor=<opaque>`. The cursor encodes `(created_at, id)` of the
  last row. Queries use `WHERE (created_at, id) < (:c, :i) ORDER BY created_at DESC, id DESC`.
  This stays fast at any depth and doesn't skip or duplicate rows when new ones are inserted.
- **Errors**: `application/problem+json` (RFC 9457) with `type`, `title`, `status`, `detail`,
  `instance`, plus `request_id` so support can find the log line.

## Consequences

- No "jump to page 37". The UI uses infinite scroll / "load more", which fits the virtualized table.
- One error shape for the whole API; the frontend has a single error handler.

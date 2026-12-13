# ADR-0001: Record architecture decisions

- **Status**: accepted
- **Date**: 2026-12-13

## Context

Decisions get made in meetings and chats, then forgotten. New joiners ask "why is it like this?"
and nobody remembers. On-prem customers' architects also ask for design rationale.

## Decision

Every significant technical decision gets a short Markdown ADR in `docs/adr/`, numbered,
reviewed in a PR like code. ADRs are immutable once accepted. To change a decision, write a
new ADR that supersedes the old one.

"Significant" = hard to reverse, affects more than one service, or adds a new runtime dependency.

## Consequences

- Design reviews have a written artifact to comment on.
- Slight overhead per decision (about 30 minutes), which we accept.

# ADR-0006: Single monorepo with pnpm workspaces and uv

- **Status**: accepted
- **Date**: 2026-12-13

## Context

The web app, API, worker, design system, and infrastructure change together.
A feature often touches the contract, the API, and the UI in one go.

## Decision

One Git repository. JavaScript packages managed by **pnpm workspaces**; Python services managed by **uv**.
The OpenAPI contract in `contract/` is the shared source of truth between frontend and backend.

## Consequences

- One PR can change API + UI + contract atomically, and be reviewed as one unit.
- CI uses path filters so a docs change doesn't run the whole pipeline.
- Needs clear CODEOWNERS so reviews still go to the right people.

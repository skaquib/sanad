# ADR-0002: Python + FastAPI (async) for backend services

- **Status**: accepted
- **Date**: 2026-12-13

## Context

The API is I/O-bound: database, Redis, RabbitMQ, JWKS fetches, long-lived SSE connections.
The team knows Python and Java. We want strong typing at the API boundary and an
OpenAPI spec we can check against our contract.

## Options considered

1. **Java + Spring Boot (WebFlux or virtual threads)**: mature, very strong ecosystem.
   Heavier images and slower iteration for a small team. Reactive style has a learning curve.
2. **Go**: excellent performance and small images. Less familiar to the team, more boilerplate
   for validation and ORM work.
3. **Python + FastAPI + SQLAlchemy 2.0 async**: async-native, Pydantic validation, automatic
   OpenAPI, fast to build. Lower raw CPU throughput, which is acceptable for an I/O-bound workload.

## Decision

FastAPI with async SQLAlchemy (asyncpg driver), Pydantic v2, Alembic migrations, `uv` for
dependency management. Layered architecture: **router → service → repository**.

## Consequences

- One event loop handles thousands of concurrent SSE connections cheaply.
- Rule: **never block the event loop**. CPU-heavy or blocking work goes to the worker.
- mypy + ruff in CI to keep Python code typed and consistent.

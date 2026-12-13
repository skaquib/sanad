# Testing strategy

```
          ▲  fewer, slower, more realistic
          │   E2E (Playwright + axe)      apps/web/e2e/             ~10 tests, minutes
          │   Integration (Testcontainers) services/api/tests/integration  real Postgres
          │   Contract (OpenAPI)           services/api/tests/contract     spec ⇄ code
          │   API (HTTP, fakes)            services/api/tests/api          real routing/middleware
          │   Unit (domain, services, UI)  tests/unit, *.test.ts(x)        ms each, hundreds
          ▼  more, faster, cheaper
```

| Layer | What it proves | Runs where | Command |
| --- | --- | --- | --- |
| Unit: domain | SLA rules, state machine | every commit | `make test-api` |
| Unit: services | business flows with in-memory fakes (tenant isolation, idempotency, outbox) | every commit | `make test-api` |
| API | status codes, problem+json, headers, auth, rate limit | every commit | `make test-api` |
| Contract | `contract/openapi.yaml` and FastAPI agree (paths, operationIds, required fields) | every commit | `make test-api` |
| Integration | real SQL: migrations, cursor index, optimistic-lock race, analytics queries | every PR (needs Docker) | `make test-integration` |
| Worker | consumer idempotency, routing keys | every commit | `make test-worker` |
| Frontend unit | design-system a11y wiring, validation, translation parity | every commit | `make test-web` |
| E2E + a11y | critical journey in a browser; axe WCAG 2.1 AA scan of every page in EN and AR | every PR, on a running stack | `make e2e` |

## Principles

- **Test behaviour, not implementation.** Tests call public service methods or HTTP endpoints,
  never private helpers.
- **Fakes over mocks.** `tests/fakes.py` implements the repository ports in memory. Tests read
  like real usage, and refactors don't break them.
- **Deterministic time.** Services take a `clock`. Tests pass a fixed clock, so SLA math is exact.
- **Real database for SQL.** SQLite would hide Postgres-specific behaviour (`SKIP LOCKED`,
  `date_trunc`, partial indexes), so integration tests use Testcontainers.
- **Every bug gets a test first.** Reproduce it in a failing test, then fix it.
  (Example in this repo: the contract test caught auto-generated health-check operationIds;
  axe caught a `role="log"` that broke list semantics.)

## Coverage

Line coverage is reported (`pytest --cov`), not gamed. Domain and services should be close to
100%. Generated code and framework wiring are excluded.

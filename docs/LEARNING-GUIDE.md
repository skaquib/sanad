# Sanad learning guide: study it, then rebuild it

This repo is a complete reference implementation of the Senior Full-Stack Engineer role
(Abu Dhabi, SaaS + on-prem + air-gapped, Arabic RTL, WCAG AA, Kubernetes/GitOps).
Each phase is a **git tag**, so you can see the project exactly as it was at the end of that phase.

## How to study with git

```bash
git tag                              # phase-0 … phase-13
git log --oneline --reverse          # the story of the project, one commit per step
git checkout phase-3                 # the whole repo as it was after phase 3
git diff phase-2 phase-3 --stat      # which files phase 3 added/changed
git diff phase-2 phase-3 -- services/api/app/api/deps.py   # exactly what changed in one file
git checkout main                    # back to the finished project
```

**Recommended method for each phase:**

1. Read this guide's section for the phase.
2. `git diff` the phase and read every changed file, top to bottom. Comments explain the *why*.
3. Run the commands in the section and see the result yourself.
4. Close the repo. On a new branch in **your own** repo, rebuild that phase from memory.
   Peek only when stuck. That's where the learning actually happens.
5. Say the interview talking points out loud until they're natural.

> Present Sanad as **your own portfolio project** (after you've rebuilt it, it is). Don't
> describe it as production experience at an employer. Interviewers respect "I built this to
> go deep on X" and can tell when it's real.

---

## Phase 0: workflow (tag `phase-0`)

**Files**: `CONTRIBUTING.md`, `.github/pull_request_template.md`, `.github/ISSUE_TEMPLATE/*`,
`.github/CODEOWNERS`, `.editorconfig`, `.gitattributes`, `.pre-commit-config.yaml`

**Concepts**: ticket → branch → PR → review → squash merge; Conventional Commits; branch
protection; CODEOWNERS; pre-commit hooks (gitleaks stops secrets before they're committed).

**JD lines**: "driving continuous improvements in engineering practices", "mentoring".

**Say it**: "Every change starts as a ticket with acceptance criteria, goes through a PR with a
template that forces the author to think about migrations, on-prem impact and RTL, and needs a
CODEOWNER approval plus green CI."

---

## Phase 1: design before code (tag `phase-1`)

**Files**: `docs/architecture.md`, `docs/data-model.md`, `docs/adr/*`, `contract/openapi.yaml`

**Concepts**: C4 diagrams (context, containers); quality goals as numbers; ADRs; design-first
OpenAPI; UUID keys + human reference; optimistic locking; state machine; cursor pagination;
RFC 9457 problem+json.

**Exercise**: write ADR-0010 for a decision you'd make differently (e.g. Kafka instead of RabbitMQ).

**Say it**: "I wrote the OpenAPI contract first and generated the TypeScript client from it. A
contract test in CI fails if the backend drifts from the spec, so frontend and backend can work
in parallel."

---

## Phase 2: backend foundation (tag `phase-2`)

**Read in this order**: `app/main.py` → `core/config.py` → `api/routes/requests.py` →
`api/deps.py` → `services/requests.py` → `repositories/interfaces.py` →
`repositories/sqlalchemy.py` → `models/service_request.py` → `migrations/versions/*0001*`

**Run**:
```bash
cd services/api && uv sync && uv run pytest -q       # 24 tests, < 1 s, no database
uv run alembic upgrade head --sql | head -40         # see the SQL a migration produces
```

**Concepts**: layered architecture (router → service → repository); dependency injection;
Unit of Work; Protocols + fakes (Dependency Inversion); async SQLAlchemy; `version_id_col`
optimistic locking; app factory + lifespan; structured JSON logs with request_id;
config validated at startup.

**Say it**: "Services depend on repository interfaces, not SQLAlchemy, so 90% of the business
tests run in memory in milliseconds; only SQL-specific behaviour is tested against real Postgres."

---

## Phase 3: security (tag `phase-3`)

**Files**: `core/security.py`, `core/rate_limit.py`, `core/security_headers.py`,
`api/deps.py`, `infra/docker/keycloak/realm-sanad.json`, `docs/security.md`, `tests/unit/test_security.py`

**Concepts**: OAuth2/OIDC resource server; JWT validation (signature via JWKS, iss, aud, exp);
**pinning the algorithm** (alg-confusion attack test); key rotation by refetching JWKS;
RBAC via `Principal.require`; tenant isolation returning 404; rate limiting with `Retry-After`;
OWASP Top 10 mapping; dev-auth guardrail.

**Say it**: "The API never trusts the token's own `alg` header. I wrote a test that forges an
HS256 token signed with a guessed secret and checks it's rejected."

---

## Phase 4: caching and messaging (tag `phase-4`)

**Files**: `models/messaging.py`, `services/requests.py` (`_publish`, `create_idempotent`),
`core/cache.py`, `api/routes/stream.py`, `services/worker/sanad_worker/*`, ADR-0004

**Run**: `make up && make migrate && make api` and `make worker` in another terminal, then create
a request at http://localhost:8000/docs and watch the worker log `outbox_published`. Open
RabbitMQ at http://localhost:15672 (sanad/sanad) and look at the queues.

**Concepts**: dual-write problem → **transactional outbox**; at-least-once delivery;
**idempotent consumers** (`processed_messages`); `FOR UPDATE SKIP LOCKED`; dead-letter queue;
quorum queues; prefetch backpressure; API **Idempotency-Key**; cache-aside with TTL;
fail-open cache; Redis pub/sub fan-out; SSE.

**Say it**: "Writing to the DB and then publishing to RabbitMQ can lose events if the process
dies in between. I write the event to an outbox table in the same transaction and a relay
publishes it. Delivery is at-least-once, so every consumer dedupes on message id."

---

## Phase 5: frontend foundation (tag `phase-5`)

**Files**: `packages/ui/src/*` (design system), `apps/web/src/auth.ts`,
`app/bff/[...path]/route.ts`, `lib/api/*`, `app/[locale]/(app)/*`, `components/*`

**Run**:
```bash
pnpm install && pnpm -r test
SANAD_WEB_AUTH_MODE=dev pnpm --filter @sanad/web dev   # with the API in SANAD_AUTH_MODE=dev
```

**Concepts**: Next.js App Router, Server vs Client Components; **BFF proxy** (no tokens or CORS
in the browser); Auth.js + Keycloak with refresh; typed API client from OpenAPI;
React Query (cache, retries, invalidation); design-system package with tokens; idempotent
form submit.

**Say it**: "Browser code never calls the API directly. It calls a same-origin BFF route that
attaches the user's token server-side, so the API can stay on an internal network, which is
exactly what on-prem government installs need."

---

## Phase 6: Arabic, RTL, accessibility (tag `phase-6`)

**Files**: `messages/ar.json`, `messages/messages.test.ts`, `components/LocaleSwitcher.tsx`,
`i18n/*`, `docs/frontend-i18n-rtl-a11y.md`

**Concepts**: `lang` + `dir`; CSS logical properties (`ms-`, `pe-`, `text-start`); `<bdi>` for
mixed-direction text; Arabic's six plural forms (ICU); translation parity test; WCAG 2.1 AA
criteria mapping; skip link; focus management on errors; `aria-live`; never colour alone.

**Exercise**: switch to Arabic and tab through every page using only the keyboard.

**Say it**: "In visual QA I found that a Latin email inside an Arabic sentence made the bidi
algorithm move the brackets. Fixing it meant isolating mixed-script values with `<bdi>`.
Automated tools don't catch that, so I check RTL by hand on every UI PR."

---

## Phase 7: data-intensive UI (tag `phase-7`)

**Files**: `components/RequestsTable.tsx`, `components/TrendChart.tsx`, `hooks/useLiveEvents.ts`,
`components/Dashboard.tsx`, `docs/frontend-performance.md`

**Concepts**: virtualization (constant DOM size); infinite scroll on cursor pages; headless
table + sorting with `aria-sort`; D3 for math, React for DOM; RTL chart axis; chart text
alternative (`<desc>` + data table); code splitting with `next/dynamic`; SSR initial data +
client refresh; throttled invalidation.

**Measured here**: 200 rows loaded, only 33 rows in the DOM after scrolling.

**Say it**: "D3 computes scales and paths, but React renders the SVG, so there's one owner of
the DOM. In Arabic the time axis runs right to left and the value axis moves to the right."

---

## Phase 8: testing (tag `phase-8`)

**Files**: `services/api/tests/{unit,api,contract,integration}`, `apps/web/e2e/*`, `docs/testing.md`

**Run**:
```bash
make test                 # unit + API + contract + worker + frontend (no Docker)
make test-integration     # real Postgres via Testcontainers (Docker needed)
make e2e                  # Playwright + axe in EN and AR (stack running)
```

**Concepts**: test pyramid; fakes vs mocks; deterministic clock; contract testing;
Testcontainers; concurrency test for optimistic locking; e2e with stored login state;
automated WCAG scans.

**Say it**: "The contract test caught real drift on its first run, and axe caught a
`role="log"` that broke list semantics for screen readers. Both would have shipped otherwise."

---

## Phase 9: observability and SLOs (tag `phase-9`)

**Files**: `core/metrics.py`, `core/telemetry.py`, `sanad_worker/metrics.py`,
`infra/docker/observability/*`, `docs/slo.md`, `docs/oncall.md`, `docs/runbooks/*`,
`docs/postmortem-template.md`

**Run**: `make up-obs`, `SANAD_OTEL_ENABLED=true make api`, open Grafana at http://localhost:3001.

**Concepts**: RED metrics; label cardinality; traces ↔ logs correlation; SLI/SLO/error budget;
**multi-window burn-rate alerts**; error budget policy; outbox lag as a key async SLI;
severity levels; incident roles; blameless postmortems.

**Say it**: "We page on error-budget burn rate, not raw error counts. A 1-hour and a 5-minute
window both have to exceed 14.4× the budget, so the alert fires fast on real incidents and
doesn't flap on a blip."

---

## Phase 10: CI/CD (tag `phase-10`)

**Files**: `.github/workflows/ci.yml`, `.github/dependabot.yml`, the Dockerfiles

**Concepts**: path filters; parallel jobs; dependency caching; generated-code drift check;
e2e against a full stack with real Keycloak login; multi-stage non-root images; Trivy scan;
cosign signing (supply chain); pip-audit / pnpm audit; Dependabot.

**Say it**: "Images are built once per commit, scanned, signed, and tagged with the git SHA.
Staging and prod run the exact same image; only config differs."

---

## Phase 11: Kubernetes, Helm, GitOps (tag `phase-11`)

**Files**: `infra/helm/sanad/*`, `infra/argocd/*`, `.github/workflows/promote.yml`,
`infra/kind/*`, `docs/deployment.md`

**Run**: `./infra/kind/up.sh` then http://sanad.localtest.me (needs kind, kubectl, helm).

**Concepts**: probes (startup vs liveness vs readiness); zero-downtime rollout; HPA; PDB;
topology spread; NetworkPolicy default-deny; pod security context; migrations as a pre-upgrade
hook; Argo CD (auto-sync, self-heal, sync windows); promotion by PR; rollback by revert.

**Say it**: "Liveness only checks the process; readiness checks dependencies. If liveness
checked the database, a DB blip would make Kubernetes restart every pod at once."

---

## Phase 12: on-prem and air-gapped (tag `phase-12`)

**Files**: `infra/airgap/*`, `infra/helm/sanad/values-onprem.yaml`, `docs/onprem-airgapped.md`,
`infra/terraform/*`, `.github/workflows/release.yml`

**Concepts**: offline bundle (images as archives, digests, checksums, signed); preflight
checks; customer-managed secrets/registry/CA; N-2 upgrade policy; backwards-compatible
migrations; `helm upgrade --atomic`; redacted support bundle; Terraform modules, remote state,
plan-in-PR; data residency (`me-central-1`).

**Say it**: "For air-gapped customers the release is a signed tarball with every image and
the chart. The installer verifies checksums, runs preflight checks, pushes images to their
registry and runs Helm. Upgrades refuse to skip more than two minor versions, so migrations
stay testable."

---

## Phase 13: senior-engineer artifacts (tag `phase-13`)

**Files**: `docs/engineering/*`, `docs/rfcs/0001-live-dashboard-updates.md`

**Concepts**: review comment prefixes (blocker/suggestion/nit/praise); design review
(RFC) with alternatives and cross-cutting concerns; mentoring rhythm, SBI feedback,
delegation ladder; onboarding to first PR in week 1; trunk-based development; SemVer for
on-prem.

**Say it**: "When I mentor, I pair with the junior at the keyboard and move them up a
delegation ladder, from watching me, to me reviewing their plan, to them reviewing others."

---

## JD → where it's demonstrated

| JD requirement | Where in this repo |
| --- | --- |
| End-to-end features: API design, data modelling, frontend, observability, deployment | Phases 1–11, e.g. the live dashboard (RFC-0001) |
| Production reliability: monitoring, SLOs, incidents, post-incident reviews | `docs/slo.md`, `alerts.yml`, `oncall.md`, `runbooks/`, `postmortem-template.md` |
| High-performance data-intensive UI, WCAG AA, RTL | `RequestsTable.tsx`, `TrendChart.tsx`, `docs/frontend-*` , `e2e/a11y.spec.ts` |
| On-call | `docs/oncall.md`, runbooks linked from every alert |
| Mentor 1–3 engineers | `docs/engineering/mentoring-guide.md`, `onboarding.md` |
| Lead design and architecture reviews | `design-review-template.md`, `rfcs/0001-*`, `docs/adr/` |
| SaaS, on-prem and air-gapped consistency | ADR-0008, `values-onprem.yaml`, `infra/airgap/` |
| Async programming and design patterns (Python) | FastAPI async, UoW, Repository, Outbox, Strategy (rate limiter/cache), DI |
| Caching, messaging/queueing, security | Phases 3–4 |
| Frontend design systems + backend services | `packages/ui` + `services/*` |
| i18n / RTL for Arabic | Phase 6 |
| Kubernetes + GitOps | Phase 11 |
| IaC (Terraform) | `infra/terraform` |
| D3 data visualisation | `TrendChart.tsx` |

# Sanad · سند

Bilingual (English / Arabic) **service-request and SLA analytics platform**.
Citizens and staff raise requests; agents work them; managers watch a live SLA dashboard.
Runs as **managed SaaS** on Kubernetes and as an **air-gapped on-prem** install.

> 📘 New here? Start with **[docs/LEARNING-GUIDE.md](docs/LEARNING-GUIDE.md)**: every phase is a
> git tag (`phase-0` … `phase-13`) you can check out and study.

| English dashboard | Arabic dashboard (RTL) |
| --- | --- |
| ![Dashboard in English](docs/screenshots/dashboard-en.png) | ![Dashboard in Arabic](docs/screenshots/dashboard-ar.png) |
| **Arabic requests table (virtualized)** | **Request detail and workflow** |
| ![Requests in Arabic](docs/screenshots/requests-ar.png) | ![Request detail](docs/screenshots/request-detail-en.png) |

## Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind 4, TanStack Query/Table/Virtual, D3, next-intl (EN/AR, RTL) |
| Design system | `packages/ui`: accessible React components + design tokens (WCAG AA contrast) |
| Auth | Keycloak (OIDC) · Auth.js on a BFF proxy · JWT validation + RBAC in the API |
| Backend | Python 3.12, FastAPI (async), SQLAlchemy 2 (asyncpg), Alembic, Pydantic v2 |
| Async | Transactional outbox → RabbitMQ → idempotent consumers · Redis cache, rate limits, pub/sub · SSE |
| Observability | OpenTelemetry → Tempo · Prometheus + burn-rate alerts · Grafana · structlog JSON → Loki |
| Delivery | Docker · GitHub Actions · Trivy · cosign · Helm · Argo CD (GitOps) · Terraform (AWS me-central-1) · offline air-gap bundle |

## Repository layout

```
apps/web            Next.js frontend (BFF proxy in src/app/bff)
packages/ui         design system
services/api        FastAPI service (router → service → repository)
services/worker     outbox relay, event consumers, SLA monitor
contract/           OpenAPI 3.1 contract (design-first, source of truth for types)
infra/docker        Docker Compose for local deps + observability stack
infra/helm/sanad    Helm chart (SaaS + on-prem)
infra/argocd        GitOps applications per environment
infra/kind          local Kubernetes cluster
infra/airgap        offline bundle build / install / upgrade / support scripts
infra/terraform     AWS platform (VPC, EKS, RDS, ElastiCache, Amazon MQ)
docs/               architecture, ADRs, RFCs, SLOs, runbooks, engineering handbook
```

## Run it locally (WSL / macOS / Linux)

Needs Docker, [uv](https://docs.astral.sh/uv/), Node 22 + pnpm (`corepack enable`).

```bash
make install    # Python + JS dependencies
make up         # Postgres, Redis, RabbitMQ, Keycloak
make migrate    # database schema
make api        # :8000   (terminal 1). API docs at http://localhost:8000/docs
make worker     #         (terminal 2)
make web        # :3000   (terminal 3). Login: agent1 / agent1pass or manager1 / manager1pass
```

Copy `services/api/.env.example` → `services/api/.env` and `apps/web/.env.example` → `apps/web/.env.local` first.

**No Keycloak?** Set `SANAD_AUTH_MODE=dev` (API) and `SANAD_WEB_AUTH_MODE=dev` (web) to run
without login. Both are refused outside local environments.

## Quality gates

```bash
make test               # unit, API, contract, worker, frontend (no Docker needed)
make test-integration   # real Postgres via Testcontainers
make e2e                # Playwright journeys + axe WCAG 2.1 AA scans in EN and AR
make lint-api           # ruff + mypy --strict
```

## Documentation map

| Topic | Doc |
| --- | --- |
| Architecture and decisions | [architecture](docs/architecture.md) · [data model](docs/data-model.md) · [ADRs](docs/adr) · [RFCs](docs/rfcs) |
| Security | [security](docs/security.md) |
| Frontend | [i18n, RTL and accessibility](docs/frontend-i18n-rtl-a11y.md) · [performance](docs/frontend-performance.md) |
| Testing | [testing strategy](docs/testing.md) |
| Operations | [observability](docs/observability.md) · [SLOs](docs/slo.md) · [on-call](docs/oncall.md) · [runbooks](docs/runbooks) · [postmortem template](docs/postmortem-template.md) |
| Delivery | [deployment and GitOps](docs/deployment.md) · [on-prem / air-gapped](docs/onprem-airgapped.md) · [Terraform](infra/terraform/README.md) |
| Team | [contributing](CONTRIBUTING.md) · [code review](docs/engineering/code-review-checklist.md) · [design review](docs/engineering/design-review-template.md) · [mentoring](docs/engineering/mentoring-guide.md) · [onboarding](docs/engineering/onboarding.md) · [releases](docs/engineering/branching-and-release.md) |

# Sanad

Bilingual (English / Arabic) service-request and SLA analytics platform.
Runs as managed SaaS and as an air-gapped on-prem install.

## Repo layout

| Path | What lives there |
| --- | --- |
| `apps/web` | Next.js frontend |
| `services/api` | FastAPI backend |
| `services/worker` | Background worker (events, SLA checks) |
| `packages/ui` | Shared design system |
| `contract` | OpenAPI contract (design-first) |
| `infra` | Docker Compose, Helm, Argo CD, Terraform, air-gap bundle |
| `docs` | Architecture, ADRs, runbooks, engineering handbook |

See `CONTRIBUTING.md` for the ticket → branch → PR → merge workflow.

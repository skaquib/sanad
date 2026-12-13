# Onboarding: day 1 to first PR

## Day 1: environment

1. Windows: install WSL2 (Ubuntu 24.04), Docker Desktop with WSL integration, VS Code + WSL extension.
   macOS/Linux: Docker + VS Code.
2. In WSL/terminal: `git`, `nvm` → Node 22, `corepack enable`, `uv`.
3. Clone and run:

```bash
git clone git@github.com:your-org/sanad.git && cd sanad
make install          # uv sync for api + worker, pnpm install
make up               # Postgres, Redis, RabbitMQ, Keycloak in Docker
make migrate
make api              # terminal 1 → http://localhost:8000/docs
make worker           # terminal 2
make web              # terminal 3 → http://localhost:3000 (login: agent1 / agent1pass)
make test             # all fast tests should pass
```

## Day 2–3: read, in this order

1. `README.md`, then `docs/architecture.md` (big picture)
2. `docs/adr/` (why things are the way they are)
3. Follow one request through the code:
   `apps/web/src/components/CreateRequestForm.tsx` → `apps/web/src/app/bff/[...path]/route.ts`
   → `services/api/app/api/routes/requests.py` → `app/services/requests.py`
   → `app/repositories/sqlalchemy.py` → outbox → `services/worker/sanad_worker/relay.py`
   → `consumers.py` → Redis → `app/api/routes/stream.py` → `hooks/useLiveEvents.ts`
4. `CONTRIBUTING.md` and `docs/engineering/code-review-checklist.md`

## Week 1: first PR

Pick an issue labelled `good-first-issue`. Pair with your mentor for the first hour.
Expect review comments: that's the process working, not a judgement.

## Weeks 2–6

- Review at least 3 PRs from others (start with `question:` and `nit:` comments).
- Shadow one on-call week; read every runbook.
- Present one thing you learned in the team's weekly knowledge-sharing slot.

# Code review checklist

Reviews exist to **share knowledge and catch risk**, not to show who's smartest. Aim to
respond within one working day. Small PRs (< 400 changed lines) get better reviews.

## How to write review comments

Prefix every comment so the author knows how much it matters:

| Prefix | Meaning | Blocks merge? |
| --- | --- | --- |
| `blocker:` | Bug, security issue, data loss risk, breaks the contract | Yes |
| `suggestion:` | Better approach; author decides | No |
| `question:` | I don't understand; please explain (maybe in a code comment) | Until answered |
| `nit:` | Style or naming; take it or leave it | No |
| `praise:` | Something done well; say it, it teaches as much as criticism | No |

Explain **why**, link the doc or ADR, and offer an alternative. "This could N+1. What about
`selectinload`?" beats "wrong".

## Checklist

### Correctness
- [ ] Does it do what the ticket's acceptance criteria say? Are edge cases handled (empty, max, concurrent)?
- [ ] Are there tests that would **fail** without this change?
- [ ] Error paths return the right problem+json status (404 vs 409 vs 422)?

### Design
- [ ] Logic in the right layer (route → service → repository)? No SQL in routes, no HTTP in services.
- [ ] New dependency or pattern? Needs an ADR.
- [ ] API change? `contract/openapi.yaml` updated first, types regenerated, contract test green.

### Data and migrations
- [ ] Migration is **backwards compatible** (old pods still work during rollout)?
- [ ] Large table? Index created `CONCURRENTLY`; no long locks; backfill in batches.
- [ ] Every query filters by `tenant_id` (through the repository)?

### Security
- [ ] Role check in the service method? Tested with a user who lacks the role?
- [ ] Input validated by Pydantic / no string-built SQL / no user-controlled URLs fetched?
- [ ] No secrets, tokens or PII in code, logs, metrics labels or error messages?

### Reliability and operations
- [ ] What happens if Postgres, Redis or RabbitMQ is slow or down? Timeouts set?
- [ ] Message consumers idempotent? Retries can't double-charge / double-send?
- [ ] New metric/log/alert needed so on-call can see this feature failing? Runbook updated?
- [ ] Works **on-prem and air-gapped** (no new internet call, configurable via env)?

### Frontend
- [ ] All strings translated (EN + AR), checked in RTL?
- [ ] Keyboard-only usable; labels, focus, `aria-live` where content changes?
- [ ] Large lists virtualized/paginated; no request per keystroke without debounce?
- [ ] Uses design-system components instead of one-off styles?

### Performance
- [ ] No N+1 queries; pagination on list endpoints; no unbounded `SELECT *`.
- [ ] Nothing blocking the async event loop (CPU work, sync I/O).

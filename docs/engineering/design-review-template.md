# Design review (RFC) template

Use for any change that takes more than about a week, crosses services, changes the data model or
the public API, or adds infrastructure. Copy to `docs/rfcs/NNNN-short-title.md`, open a PR,
and book a 45-minute review. Decisions that come out of it become ADRs.

---

# RFC-NNNN: <title>

| | |
| --- | --- |
| Author(s) | |
| Reviewers | backend lead, frontend lead, SRE, security (if auth/data touched) |
| Status | draft → in review → accepted / rejected |
| Ticket | |

## 1. Context and problem
What's wrong today, for whom, with evidence (metrics, support tickets).

## 2. Goals and non-goals
- Goals (measurable):
- Non-goals (explicitly out of scope):

## 3. Proposal
- Architecture diagram (Mermaid)
- API changes (OpenAPI diff)
- Data model changes + **migration plan** (expand → migrate → contract)
- Frontend changes (screens, i18n/RTL, accessibility impact)

## 4. Alternatives considered
At least two, with why they lost. "Do nothing" is always an option.

## 5. Cross-cutting concerns
| Concern | Answer |
| --- | --- |
| Security / threat model | Who could abuse this? What data is exposed? |
| Multi-tenancy | How is tenant isolation guaranteed? |
| Performance / scale | Expected load, query plans, caching |
| Reliability | Failure modes, retries, idempotency, timeouts |
| Observability | New metrics, logs, traces, alerts, runbook |
| On-prem / air-gapped | New dependency? Config? Upgrade path for customers? |
| Rollout | Feature flag? Backfill? Rollback plan? |

## 6. Testing plan
Unit / integration / e2e / load test needed?

## 7. Open questions

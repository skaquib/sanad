# Service level objectives

**SLI** = what we measure. **SLO** = the target. **Error budget** = how much failure the SLO
allows (100% − SLO). The budget turns reliability into a shared decision between product and
engineering, instead of an argument.

## SLOs (30-day rolling window)

| # | User journey | SLI (how it's measured) | SLO | Error budget / 30 days |
| --- | --- | --- | --- | --- |
| 1 | API availability | non-5xx responses ÷ all responses (`http_requests_total`) | 99.9% | about 43 min of full outage |
| 2 | API latency | requests faster than 300 ms ÷ all (excludes SSE stream) | 95% | 5% of requests may be slower |
| 3 | Event freshness | time from DB commit to event published (outbox lag) < 60 s | 99% of minutes | about 7 h |
| 4 | Dashboard freshness | KPIs reflect changes within 5 s (cache TTL + SSE) | best effort | not paged |

**Why not 100%?** Each extra "9" costs roughly 10× more effort, and users can't tell 99.99% from
99.9% for a back-office tool. The budget pays for deploys, migrations and experiments.

## Alerting on SLOs

We alert on **burn rate** (how fast the budget is being spent), not on raw error counts.
See `infra/docker/observability/alerts.yml`:

| Alert | Condition | Action |
| --- | --- | --- |
| Fast burn | 1h and 5m error ratio > 14.4 × budget (budget gone in about 2 days) | **Page** on-call |
| Slow burn | 6h error ratio > 6 × budget | Ticket, next business day |
| Latency | p95 > 300 ms for 10 min | **Page** |
| Outbox lag | > 60 s for 5 min | **Page** (dashboards and notifications are stale) |

The two windows (1h + 5m) mean the alert fires quickly on real incidents and stops quickly
once fixed, without flapping on a short spike.

## Error budget policy

| Budget remaining | Team behaviour |
| --- | --- |
| > 50% | Ship normally. Experiments welcome. |
| 25–50% | Extra review on risky changes; prioritise reliability tickets in planning. |
| < 25% | Feature freeze for this service except fixes; every incident gets a postmortem. |
| Exhausted | Only reliability work until the budget recovers. Agreed with product in advance. |

## Per-tenant / on-prem

On-prem customers run their own Prometheus. The same rules and dashboards ship in the
air-gap bundle (`infra/airgap`), so their operations team gets the same alerts we use.

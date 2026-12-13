# On-call

## Rotation

- Weekly rotation, Sunday 09:00 GST handover (UAE work week). Primary + secondary.
- Primary acknowledges a page within **15 minutes**; if not, it escalates to secondary, then to
  the engineering manager.
- Pages only come from SLO-based alerts (see `slo.md`). Everything else is a ticket.
- After a night page, the on-call engineer starts late the next day. Being on call is paid work.

## Severity levels

| Sev | Meaning | Example | Response |
| --- | --- | --- | --- |
| SEV1 | Outage or data risk for many users | API down; wrong tenant's data visible | Page, incident channel, status page, postmortem required |
| SEV2 | Major feature broken, workaround exists | Live dashboard frozen (outbox lag) | Page in business hours, postmortem required |
| SEV3 | Minor degradation | One report slow | Ticket, fix this sprint |
| SEV4 | Cosmetic | RTL misalignment in a tooltip | Backlog |

## Incident roles (SEV1/SEV2)

- **Incident commander (IC)**: coordinates, decides, doesn't debug. Default = on-call primary until handed over.
- **Ops lead**: hands on keyboard, investigating and mitigating.
- **Comms lead**: updates stakeholders / customer success every 30 minutes.
- **Scribe**: timeline in the incident channel (feeds the postmortem).

## The incident loop

1. **Acknowledge** the page.
2. **Assess** impact: which tenants, which journeys, since when? (Grafana overview dashboard.)
3. **Mitigate first, fix later**: roll back (Argo CD → previous revision), scale up, toggle a feature flag.
4. **Communicate**: post in `#incident-<date>-<name>`; update every 30 minutes.
5. **Resolve** when SLIs are back within SLO.
6. **Postmortem** within 5 business days (`postmortem-template.md`). Blameless.

## Handover checklist

- [ ] Open incidents and their state
- [ ] Alerts that fired and were silenced (and why)
- [ ] Risky deploys planned this week
- [ ] Customer on-prem upgrades scheduled this week

## Runbooks

| Alert | Runbook |
| --- | --- |
| SanadApiErrorBudgetFastBurn / SlowBurn | `runbooks/api-high-error-rate.md` |
| SanadApiLatencyHigh | `runbooks/api-high-latency.md` |
| SanadOutboxLagging / SanadWorkerDown | `runbooks/outbox-lag.md` |
| SanadDeadLetterQueueNotEmpty | `runbooks/dead-letter-queue.md` |
| SanadSlaBreachSpike | `runbooks/sla-breach-spike.md` |

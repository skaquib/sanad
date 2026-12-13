# Postmortem: <short title>

> **Blameless.** We look for causes in systems and processes, not people. If someone made a
> mistake, the question is "what made that mistake easy to make?"

| | |
| --- | --- |
| Date | YYYY-MM-DD |
| Severity | SEV1 / SEV2 |
| Duration | detected HH:MM → mitigated HH:MM → resolved HH:MM (GST) |
| Authors | |
| Status | draft / reviewed / actions complete |

## Summary

Two or three sentences a non-engineer can understand: what broke, who was affected, how long.

## Impact

- Users / tenants affected:
- Requests failed or delayed (numbers from metrics):
- Error budget consumed: X% of the 30-day budget
- Data loss: yes / no

## Timeline

| Time (GST) | Event |
| --- | --- |
| 10:02 | Deploy of v1.8.0 started (Argo CD sync) |
| 10:09 | `SanadApiErrorBudgetFastBurn` paged on-call |
| 10:12 | IC declared SEV2, rollback started |
| 10:15 | Error rate back to baseline |

## Root cause(s)

Use "5 whys" until you reach something we can change. There is often more than one cause.

## What went well

## What went badly

## Where we got lucky

## Action items

| Action | Type (prevent / detect / mitigate) | Owner | Ticket | Due |
| --- | --- | --- | --- | --- |
| Add migration lint to CI | prevent | | | |
| Alert on X sooner | detect | | | |

## Lessons for other teams

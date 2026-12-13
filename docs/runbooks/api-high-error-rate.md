# Runbook: API high error rate (5xx)

**Alert**: `SanadApiErrorBudgetFastBurn` (page) / `SanadApiErrorBudgetSlowBurn` (ticket)
**Impact**: users see "Something went wrong"; requests can't be created or updated.

## 1. Triage (5 minutes)

1. Grafana → *Sanad: service overview* → "5xx error ratio" and "Requests per second by route".
   - One route or all routes? One route usually means a code path. All routes usually means a dependency.
2. Did a deploy just happen? Argo CD → `sanad-prod` → History.
   - **Yes, within 30 minutes → roll back first** (Argo CD → History → previous revision → Rollback). Investigate after.
3. Check readiness: `kubectl -n sanad get pods`. Are pods restarting or `0/1 Ready`?

## 2. Diagnose

| Symptom | Likely cause | Check |
| --- | --- | --- |
| `/readyz` shows `database: unavailable` | Postgres down, connection limit or failover | `kubectl -n sanad logs deploy/sanad-api \| grep -i "connection"`; DB dashboard: connections vs `max_connections` |
| Errors on one route only | Bug or bad data | Loki: `{app="sanad-api"} \| json \| status>=500 \| route="..."` → open the `trace_id` in Tempo |
| `QueuePool limit ... overflow` in logs | Pool exhausted (slow queries or leaked sessions) | Postgres `pg_stat_activity` for long-running queries |
| 401s (not 5xx) after a Keycloak change | JWKS rotated or issuer URL changed | `curl $OIDC_ISSUER/protocol/openid-connect/certs` from inside a pod |

Useful commands:

```bash
kubectl -n sanad get pods -l app.kubernetes.io/name=sanad-api
kubectl -n sanad logs deploy/sanad-api --since=15m | grep '"level": "error"' | head
kubectl -n sanad top pods
```

## 3. Mitigate

- Roll back the release (Argo CD) or scale up: `kubectl -n sanad scale deploy/sanad-api --replicas=6`.
- If the database is the bottleneck: temporarily raise the analytics cache TTL
  (`SANAD_ANALYTICS_CACHE_SECONDS=60` in the env values) to cut read load.

## 4. Follow up

- Postmortem for SEV1/SEV2.
- Add a test that reproduces the failure before fixing.

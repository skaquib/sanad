# Deployment: Kubernetes, Helm and GitOps

## The flow from commit to production

```mermaid
flowchart LR
    pr[PR merged to main] --> ci[CI: test, build, scan, sign<br/>push images tagged with git SHA]
    ci --> promoteS[promote workflow<br/>PR: staging image.tag = SHA]
    promoteS --> argoS[Argo CD syncs staging]
    argoS --> verify[Smoke + e2e on staging]
    verify --> promoteP[promote workflow<br/>PR: prod image.tag = SHA<br/>2 approvals]
    promoteP --> argoP[Argo CD syncs prod]
```

- **Build once, deploy many**: the same image (same SHA) goes to staging and then prod.
  Only configuration differs between environments.
- **Git is the source of truth**: nobody runs `kubectl apply` or `helm upgrade` against
  production by hand. Argo CD reverts manual drift (`selfHeal: true`).
- **Rollback = revert the promotion PR** (or Argo CD → History → Rollback during an incident).

## What the Helm chart deploys (`infra/helm/sanad`)

| Template | Resources | Production-grade details |
| --- | --- | --- |
| `api.yaml` | Deployment, Service, HPA | startup/liveness/readiness probes, `maxUnavailable: 0`, zone spread, `preStop` sleep, config checksum triggers a rollout |
| `worker.yaml` | Deployment, headless Service | 45 s graceful shutdown for in-flight messages, metrics port |
| `web.yaml` | Deployment, Service | secrets from `secretKeyRef`, writable cache on emptyDir |
| `migrations.yaml` | Job (Helm `pre-upgrade` / Argo `PreSync` hook) | upgrade stops if migration fails |
| `ingress.yaml` | Ingress | only the web app is public; SSE-friendly nginx annotations |
| `policies.yaml` | PodDisruptionBudgets, NetworkPolicies, ServiceMonitor | default-deny networking, safe node drains |
| `configmap.yaml` | ConfigMap | all non-secret config as env vars |

Every pod runs as non-root, read-only root filesystem, all Linux capabilities dropped,
`RuntimeDefault` seccomp profile.

## Secrets

The chart never contains secret values. It references `existingSecret` (default `sanad-secrets`):

- **SaaS**: External Secrets Operator syncs from AWS Secrets Manager.
- **On-prem**: the customer creates the Secret (or uses Sealed Secrets / Vault).

## Run it on your laptop in Kubernetes (kind)

```bash
# one-time installs (inside WSL Ubuntu)
go install sigs.k8s.io/kind@latest          # or: brew/choco install kind
sudo snap install kubectl --classic && sudo snap install helm --classic

./infra/kind/up.sh                          # cluster + ingress + deps + Keycloak + Sanad
kubectl -n sanad get pods                    # everything Running
open http://sanad.localtest.me               # login: agent1 / agent1pass
kind delete cluster --name sanad             # clean up
```

## Useful kubectl for on-call

```bash
kubectl -n sanad get pods -o wide
kubectl -n sanad describe pod <pod>                 # events: OOMKilled, ImagePullBackOff, probes failing
kubectl -n sanad logs deploy/sanad-api --since=10m
kubectl -n sanad rollout status deploy/sanad-api
kubectl -n sanad rollout undo deploy/sanad-api      # emergency only; then fix Git (Argo would revert it)
kubectl -n sanad top pods                           # needs metrics-server
kubectl -n sanad port-forward svc/sanad-api 8000    # call the API directly
```

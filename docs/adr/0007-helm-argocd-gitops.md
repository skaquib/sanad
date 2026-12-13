# ADR-0007: Helm for packaging, Argo CD for GitOps

- **Status**: accepted
- **Date**: 2026-12-13

## Context

We deploy to our own SaaS clusters and ship to customer clusters. We want one package format
for both, and a deployment process where Git is the single source of truth.

## Decision

- **Helm chart** `infra/helm/sanad` is the product package. Environment differences live only in values files.
- **Argo CD** watches `infra/argocd` in Git. Promotion = PR that changes an image tag in an env values file.
- No one runs `kubectl apply` against production by hand.

## Consequences

- Every production change is a reviewed, revertable commit (audit trail for free).
- Drift is detected and corrected automatically.
- On-prem customers who don't run Argo CD can still `helm upgrade` the same chart.

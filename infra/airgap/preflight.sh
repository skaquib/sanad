#!/usr/bin/env bash
# Checks the customer environment BEFORE touching anything. Safe to run any time.
#   ./preflight.sh --registry registry.customer.local/sanad --namespace sanad
set -uo pipefail

REGISTRY="" NAMESPACE="sanad" FAILED=0
while [[ $# -gt 0 ]]; do
  case $1 in
    --registry) REGISTRY=$2; shift 2 ;;
    --namespace) NAMESPACE=$2; shift 2 ;;
    *) echo "unknown arg $1"; exit 2 ;;
  esac
done

ok()   { printf '  \033[32m✔\033[0m %s\n' "$1"; }
fail() { printf '  \033[31m✘\033[0m %s\n' "$1"; FAILED=1; }

echo "Preflight checks"
for bin in kubectl helm skopeo sha256sum; do
  command -v "$bin" >/dev/null && ok "$bin installed" || fail "$bin is required"
done

kubectl version -o json >/dev/null 2>&1 && ok "kubectl can reach the cluster" || fail "cannot reach the Kubernetes API"
minor=$(kubectl version -o json 2>/dev/null | sed -n 's/.*"minor": *"\([0-9]*\).*/\1/p' | tail -1)
[[ -n "$minor" && "$minor" -ge 27 ]] && ok "Kubernetes 1.$minor (>= 1.27)" || fail "Kubernetes >= 1.27 required"

kubectl auth can-i create deployments -n "$NAMESPACE" >/dev/null 2>&1 \
  && ok "permission to deploy in namespace $NAMESPACE" || fail "no permission to create deployments in $NAMESPACE"

kubectl get ingressclass >/dev/null 2>&1 && ok "an IngressClass exists" || fail "no IngressClass found"

if kubectl -n "$NAMESPACE" get secret sanad-secrets >/dev/null 2>&1; then
  for key in SANAD_DATABASE_URL SANAD_REDIS_URL SANAD_RABBITMQ_URL AUTH_SECRET AUTH_KEYCLOAK_SECRET; do
    kubectl -n "$NAMESPACE" get secret sanad-secrets -o "jsonpath={.data.$key}" | grep -q . \
      && ok "secret key $key present" || fail "secret sanad-secrets is missing key $key"
  done
else
  fail "secret sanad-secrets not found in $NAMESPACE (see INSTALL.md §3)"
fi

[[ -n "$REGISTRY" ]] && { skopeo list-tags "docker://${REGISTRY}/sanad-api" >/dev/null 2>&1 \
  && ok "registry $REGISTRY reachable" || echo "  ! registry $REGISTRY not reachable yet (ok before first push if credentials are set)"; }

[[ $FAILED -eq 0 ]] && echo "All checks passed." || { echo "Fix the items above, then re-run."; exit 1; }

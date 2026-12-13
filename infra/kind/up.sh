#!/usr/bin/env bash
# Spin up the whole platform on a local Kubernetes cluster (kind), the same way it runs in prod.
# Needs: docker, kind, kubectl, helm.   Usage: ./infra/kind/up.sh
set -euo pipefail
cd "$(dirname "$0")/../.."

CLUSTER=sanad
NS=sanad

echo "==> 1/6 Create cluster"
kind get clusters | grep -qx "$CLUSTER" || kind create cluster --name "$CLUSTER" --config infra/kind/kind-config.yaml

echo "==> 2/6 Install ingress-nginx"
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.12.0/deploy/static/provider/kind/deploy.yaml
kubectl -n ingress-nginx wait --for=condition=ready pod -l app.kubernetes.io/component=controller --timeout=180s

# *.sanad.localtest.me resolves to 127.0.0.1, which inside a pod is the pod itself.
# Rewrite it to the ingress controller so pods reach Keycloak by the SAME URL as the browser.
kubectl -n kube-system get configmap coredns -o yaml \
  | grep -q "sanad.localtest.me" || kubectl -n kube-system get configmap coredns -o yaml \
  | sed 's/^\(\s*\)ready$/\1rewrite name regex (.*\\.)?sanad\\.localtest\\.me ingress-nginx-controller.ingress-nginx.svc.cluster.local answer auto\n\1ready/' \
  | kubectl apply -f -
kubectl -n kube-system rollout restart deployment/coredns

echo "==> 3/6 Build images and load them into the cluster (no registry needed)"
docker build -t sanad.local/sanad-api:dev services/api
docker build -t sanad.local/sanad-worker:dev -f services/worker/Dockerfile services
docker build -t sanad.local/sanad-web:dev -f apps/web/Dockerfile .
for c in api worker web; do kind load docker-image "sanad.local/sanad-$c:dev" --name "$CLUSTER"; done

echo "==> 4/6 Dependencies (dev-only Postgres, Redis, RabbitMQ)"
kubectl create namespace "$NS" --dry-run=client -o yaml | kubectl apply -f -
kubectl -n "$NS" create configmap keycloak-realm --from-file=infra/docker/keycloak/realm-sanad.json \
  --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f infra/kind/dependencies.yaml
kubectl -n "$NS" rollout status statefulset/postgres --timeout=180s

echo "==> 5/6 Install the Sanad Helm chart"
helm upgrade --install sanad infra/helm/sanad -n "$NS" -f infra/kind/values-kind.yaml --wait --timeout 10m

echo "==> 6/6 Done"
kubectl -n "$NS" get pods
echo "Open http://sanad.localtest.me  (login: agent1 / agent1pass)"

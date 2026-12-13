#!/usr/bin/env bash
# Collects diagnostics the customer can send to our support team. Secrets are NOT collected
# (we export object metadata only, and redact anything that looks like a credential).
#   ./support-bundle.sh [namespace]
set -uo pipefail
NS=${1:-sanad}
DIR="sanad-support-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$DIR/logs"

kubectl version -o yaml                       > "$DIR/kubernetes-version.yaml" 2>&1
helm -n "$NS" list -o yaml                    > "$DIR/helm-releases.yaml" 2>&1
helm -n "$NS" history sanad                   > "$DIR/helm-history.txt" 2>&1
kubectl -n "$NS" get all,ingress,pdb,hpa -o wide > "$DIR/resources.txt" 2>&1
kubectl -n "$NS" describe pods                > "$DIR/pods-describe.txt" 2>&1
kubectl -n "$NS" get events --sort-by=.lastTimestamp > "$DIR/events.txt" 2>&1
kubectl -n "$NS" get configmap -o yaml        > "$DIR/configmaps.yaml" 2>&1

for pod in $(kubectl -n "$NS" get pods -l app.kubernetes.io/part-of=sanad -o name); do
  kubectl -n "$NS" logs "$pod" --all-containers --since=24h --tail=5000 > "$DIR/logs/${pod#pod/}.log" 2>&1
  kubectl -n "$NS" logs "$pod" --all-containers --previous --tail=2000 > "$DIR/logs/${pod#pod/}.previous.log" 2>/dev/null
done

# Redact anything credential-shaped before it leaves the building.
find "$DIR" -type f -exec sed -i -E \
  -e 's#(postgres(ql)?(\+asyncpg)?|amqp|redis)://[^@ "]+@#\1://REDACTED@#g' \
  -e 's#(Bearer )[A-Za-z0-9._-]+#\1REDACTED#g' \
  -e 's#("?(password|secret|token)"?[:=] *)("[^"]*"|[^", ]+)#\1"REDACTED"#Ig' {} +

tar -czf "${DIR}.tar.gz" "$DIR" && rm -rf "$DIR"
echo "Created ${DIR}.tar.gz. Review it, then attach it to your support ticket."

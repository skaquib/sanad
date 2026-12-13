#!/usr/bin/env bash
# Upgrade an existing install to the version in this bundle.
#   ./upgrade.sh --registry registry.customer.local/sanad --values customer-values.yaml
#
# Safety rules:
#  - Take a database backup first (the script asks you to confirm).
#  - Supported paths: from the previous TWO minor versions (N-2). Older → upgrade in steps.
#  - Migrations are backwards compatible, so old pods keep working during the rollout.
#  - If anything fails: `helm rollback sanad` restores the previous release.
set -euo pipefail
cd "$(dirname "$0")"

REGISTRY="" VALUES="" NAMESPACE="sanad"
while [[ $# -gt 0 ]]; do
  case $1 in
    --registry) REGISTRY=$2; shift 2 ;;
    --values) VALUES=$2; shift 2 ;;
    --namespace) NAMESPACE=$2; shift 2 ;;
    *) echo "unknown arg $1"; exit 2 ;;
  esac
done
: "${REGISTRY:?--registry is required}"
NEW=$(cat VERSION)
CURRENT=$(helm -n "$NAMESPACE" list -f '^sanad$' -o json | sed -n 's/.*"app_version":"\([^"]*\)".*/\1/p')
echo "Upgrading Sanad ${CURRENT:-unknown} → ${NEW}"

cur_minor=$(echo "$CURRENT" | cut -d. -f2); new_minor=$(echo "$NEW" | cut -d. -f2)
cur_major=$(echo "$CURRENT" | cut -d. -f1); new_major=$(echo "$NEW" | cut -d. -f1)
if [[ "$cur_major" == "$new_major" && $((new_minor - cur_minor)) -gt 2 ]]; then
  echo "Upgrading more than 2 minor versions at once is not supported. Upgrade in steps."; exit 1
fi

read -r -p "Have you taken a database backup (pg_dump) in the last hour? [yes/no] " answer
[[ "$answer" == "yes" ]] || { echo "Aborting. Back up first (INSTALL.md §6)."; exit 1; }

sha256sum --quiet -c SHA256SUMS
./preflight.sh --registry "$REGISTRY" --namespace "$NAMESPACE"

while read -r image digest file; do
  skopeo copy "docker-archive:images/${file}" "docker://${REGISTRY}/$(basename "${image%%:*}"):${image##*:}"
done < images.lock

helm upgrade sanad "chart/sanad-${NEW}.tgz" --namespace "$NAMESPACE" \
  -f values-onprem.yaml ${VALUES:+-f "$VALUES"} \
  --set global.imageRegistry="$REGISTRY" --set image.tag="$NEW" \
  --wait --timeout 15m --atomic   # --atomic: auto-rollback if the upgrade fails

echo "Upgrade complete. If you see problems: helm -n ${NAMESPACE} rollback sanad"

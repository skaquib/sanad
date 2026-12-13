#!/usr/bin/env bash
# First-time install from the offline bundle (no internet needed).
#   ./install.sh --registry registry.customer.local/sanad --values customer-values.yaml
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
VERSION=$(cat VERSION)

echo "==> 1/4 Verify bundle integrity"
sha256sum --quiet -c SHA256SUMS

echo "==> 2/4 Preflight"
./preflight.sh --registry "$REGISTRY" --namespace "$NAMESPACE"

echo "==> 3/4 Push images to ${REGISTRY}"
while read -r image digest file; do
  target="${REGISTRY}/$(basename "${image%%:*}"):${image##*:}"
  skopeo copy "docker-archive:images/${file}" "docker://${target}"
  echo "    ${target}"
done < images.lock

echo "==> 4/4 Helm install (migrations run as a pre-install hook)"
helm upgrade --install sanad "chart/sanad-${VERSION}.tgz" \
  --namespace "$NAMESPACE" --create-namespace \
  -f values-onprem.yaml ${VALUES:+-f "$VALUES"} \
  --set global.imageRegistry="$REGISTRY" \
  --set image.tag="$VERSION" \
  --wait --timeout 15m

echo "Installed Sanad ${VERSION}. Verify: kubectl -n ${NAMESPACE} get pods"

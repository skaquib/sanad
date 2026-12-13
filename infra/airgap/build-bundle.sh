#!/usr/bin/env bash
# Build the offline install bundle for one release (runs in CI on a release tag; ADR-0008).
#   VERSION=1.4.0 SOURCE_REGISTRY=ghcr.io/your-org ./infra/airgap/build-bundle.sh
# Output: infra/airgap/dist/sanad-<version>-airgap.tar.gz  (+ .sha256)
set -euo pipefail
cd "$(dirname "$0")/../.."

: "${VERSION:?set VERSION}"
: "${SOURCE_REGISTRY:?set SOURCE_REGISTRY}"
NAME="sanad-${VERSION}-airgap"
OUT="infra/airgap/dist/${NAME}"
rm -rf "$OUT" && mkdir -p "$OUT/images" "$OUT/chart" "$OUT/observability" "$OUT/docs"

echo "==> Exporting images (multi-arch digests pinned in images.lock)"
: > "$OUT/images.lock"
grep -v '^#' infra/airgap/images.txt | grep -v '^$' \
  | sed "s|\${VERSION}|${VERSION}|g; s|\${SOURCE_REGISTRY}|${SOURCE_REGISTRY}|g" \
  | while read -r image; do
      file="$OUT/images/$(echo "$image" | tr '/:' '__').tar"
      # skopeo copies straight from the registry to an archive: no Docker daemon needed.
      skopeo copy --override-arch amd64 "docker://${image}" "docker-archive:${file}:${image}"
      digest=$(skopeo inspect --format '{{.Digest}}' "docker://${image}")
      echo "${image} ${digest} $(basename "$file")" >> "$OUT/images.lock"
    done

echo "==> Packaging Helm chart ${VERSION}"
helm package infra/helm/sanad --version "$VERSION" --app-version "$VERSION" -d "$OUT/chart"
cp infra/helm/sanad/values-onprem.yaml "$OUT/"

echo "==> Scripts, monitoring rules and docs"
cp infra/airgap/install.sh infra/airgap/upgrade.sh infra/airgap/preflight.sh infra/airgap/support-bundle.sh "$OUT/"
cp infra/docker/observability/alerts.yml "$OUT/observability/prometheus-alerts.yml"
cp infra/docker/observability/grafana/dashboards/sanad-overview.json "$OUT/observability/"
cp docs/onprem-airgapped.md "$OUT/docs/INSTALL.md"
cp docs/runbooks/*.md "$OUT/docs/"
cp -r services/api/migrations "$OUT/docs/migrations-reference"   # for the customer's DBA review
echo "$VERSION" > "$OUT/VERSION"

echo "==> Checksums (the installer refuses to run if anything was altered)"
(cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)

tar -C infra/airgap/dist -czf "infra/airgap/dist/${NAME}.tar.gz" "$NAME"
sha256sum "infra/airgap/dist/${NAME}.tar.gz" > "infra/airgap/dist/${NAME}.tar.gz.sha256"
echo "==> Built infra/airgap/dist/${NAME}.tar.gz"

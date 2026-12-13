# ADR-0008: Air-gapped delivery as a versioned offline bundle

- **Status**: accepted
- **Date**: 2026-12-13

## Context

Some customers run Sanad on networks with no internet access. They cannot pull images from
public registries, fetch Helm charts, or reach CDNs, telemetry endpoints, or font servers.

## Decision

Each release produces `sanad-<version>-airgap.tar.gz` containing:

- all container images as OCI tarballs (`images/`), listed in `images.txt`
- the Helm chart `.tgz` and `values-onprem.yaml`
- `install.sh` / `upgrade.sh`, which push images to the customer's private registry and run Helm
- `SHA256SUMS` for integrity checks, and release notes

Product rules that make this work:

- No runtime calls to the internet: fonts are self-hosted, no CDN scripts, telemetry goes only to an in-cluster collector.
- All config via values / env vars, including registry prefix and TLS CA bundle.
- Database migrations run as a Helm pre-upgrade Job, so upgrades are one command.

## Consequences

- Release pipeline is heavier (bundle build + checksum + test install in CI).
- We must test the air-gapped install path, not just SaaS. A kind cluster with no egress is used in CI.

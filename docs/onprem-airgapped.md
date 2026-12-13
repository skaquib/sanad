# Sanad on-premises installation (air-gapped)

This guide is shipped inside every offline bundle as `docs/INSTALL.md`.

## 1. What you receive

```
sanad-<version>-airgap.tar.gz
├── VERSION, SHA256SUMS, images.lock
├── images/                 all container images as archives
├── chart/sanad-<v>.tgz     Helm chart
├── values-onprem.yaml      baseline configuration
├── preflight.sh install.sh upgrade.sh support-bundle.sh
├── observability/          Prometheus alert rules + Grafana dashboard
└── docs/                   this guide, runbooks, migration reference for your DBA
```

Verify the download before copying it into the secure network:
`sha256sum -c sanad-<version>-airgap.tar.gz.sha256`

## 2. Requirements

| Item | Minimum |
| --- | --- |
| Kubernetes | 1.27+ (vanilla, OpenShift 4.14+, RKE2, Tanzu) |
| Capacity | 6 vCPU, 12 GiB RAM for Sanad pods (excluding database) |
| PostgreSQL | 15+ (yours, or the bundled image for small installs) |
| Redis | 7+ |
| RabbitMQ | 3.13+ with quorum queues |
| Identity | Keycloak 24+ (bundled) or your existing OIDC provider |
| Registry | Any OCI registry reachable from the cluster (Harbor, Nexus, Artifactory, OpenShift) |
| Tools on the install host | `kubectl`, `helm` 3.14+, `skopeo`, `sha256sum` |

## 3. Create the secret

```bash
kubectl create namespace sanad
kubectl -n sanad create secret generic sanad-secrets \
  --from-literal=SANAD_DATABASE_URL='postgresql+asyncpg://sanad:<pw>@db.customer.local:5432/sanad' \
  --from-literal=SANAD_REDIS_URL='redis://redis.customer.local:6379/0' \
  --from-literal=SANAD_RABBITMQ_URL='amqp://sanad:<pw>@mq.customer.local:5672/' \
  --from-literal=AUTH_SECRET="$(openssl rand -base64 32)" \
  --from-literal=AUTH_KEYCLOAK_SECRET='<client secret from Keycloak>'
```

## 4. Configure

Create `customer-values.yaml` with your hostnames:

```yaml
config:
  SANAD_OIDC_ISSUER: https://keycloak.customer.local/realms/sanad
  SANAD_CORS_ORIGINS: '["https://sanad.customer.local"]'
web:
  auth:
    keycloakIssuer: https://keycloak.customer.local/realms/sanad
ingress:
  host: sanad.customer.local
  tlsSecretName: sanad-tls     # certificate from your internal CA
```

## 5. Install

```bash
tar xzf sanad-1.4.0-airgap.tar.gz && cd sanad-1.4.0-airgap
./preflight.sh --registry registry.customer.local/sanad
./install.sh   --registry registry.customer.local/sanad --values ../customer-values.yaml
```

## 6. Upgrade

1. **Back up** the database: `pg_dump -Fc -d sanad > sanad-$(date +%F).dump`.
2. Read the release notes (breaking changes, minimum version).
3. `./upgrade.sh --registry registry.customer.local/sanad --values ../customer-values.yaml`
4. If anything goes wrong, the upgrade auto-rolls back (`--atomic`). Manual rollback:
   `helm -n sanad rollback sanad`.

**Version policy**

- Upgrades are supported from the previous **two minor versions** (1.2 → 1.4 is fine; 1.1 → 1.4
  must go via 1.3). This keeps migrations testable.
- Database migrations are **backwards compatible within a release** (expand → migrate → contract),
  so the old and new pods both work during a rolling update. Destructive changes (dropping a
  column) happen only one release after the code stopped using it.
- Your DBA can review every migration in `docs/migrations-reference/` before upgrading,
  or render the SQL offline: `alembic upgrade <from>:<to> --sql`.

## 7. Monitoring

Load `observability/prometheus-alerts.yml` into your Prometheus and import the Grafana
dashboard. Alerts link to the runbooks in `docs/`.

## 8. Getting support

Run `./support-bundle.sh` and attach the generated archive to your ticket. It contains logs,
events and resource states, with credentials redacted. Review it before sending.

## How we keep it air-gap-safe (for engineers)

- No runtime call to the public internet: no CDN, no Google Fonts, no SaaS telemetry,
  no license server. CI tests the install on a cluster with egress blocked.
- Every external URL is configuration (issuer, registry, OTel endpoint, CA bundle).
- Images pinned by digest in `images.lock`; bundle integrity via `SHA256SUMS`.

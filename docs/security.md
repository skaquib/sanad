# Security design

How Sanad addresses the **OWASP Top 10 (2021)** and the parts of **OWASP ASVS Level 2**
that matter most for a government-facing API.

## Authentication flow

```mermaid
sequenceDiagram
    participant B as Browser
    participant W as web (Next.js server)
    participant K as Keycloak
    participant A as api

    B->>W: GET /dashboard (no session)
    W-->>B: redirect to Keycloak (Authorization Code + PKCE)
    B->>K: login (username/password, or AD via LDAP federation)
    K-->>B: redirect back with one-time code
    B->>W: /api/auth/callback?code=...
    W->>K: exchange code + client secret + PKCE verifier for tokens
    W-->>B: encrypted, httpOnly session cookie (tokens never touch JS)
    B->>W: page request
    W->>A: GET /api/v1/... Authorization: Bearer <access token>
    A->>A: verify signature (JWKS), iss, aud, exp → Principal
```

The Next.js server acts as a **BFF (backend-for-frontend)**: refresh tokens stay server-side.

## OWASP Top 10 mapping

| Risk | Where it's handled |
| --- | --- |
| A01 Broken access control | `Principal.require(...)` role checks in every service method; tenant filter inside repositories; cross-tenant access returns 404 (no existence leak). |
| A02 Cryptographic failures | TLS at the ingress; HSTS header outside local; JWTs verified with RS256 and a pinned algorithm list. |
| A03 Injection | SQLAlchemy bound parameters only (no string-built SQL); Pydantic validates every input; `extra="forbid"` rejects unknown fields. |
| A04 Insecure design | Threat-model notes in design reviews (`docs/engineering/design-review-template.md`); state machine prevents illegal workflow jumps. |
| A05 Security misconfiguration | Settings validated at startup; `AUTH_MODE=dev` refused outside local/test; Swagger docs disabled in production; security headers middleware. |
| A06 Vulnerable components | Dependabot + Trivy image scan + `pip-audit` / `pnpm audit` in CI (phase 10). |
| A07 Identification and auth failures | Keycloak handles passwords, brute-force protection, MFA option; short-lived (5 min) access tokens. |
| A08 Software and data integrity | Signed images + SHA256SUMS in air-gap bundle; GitOps means only reviewed commits deploy. |
| A09 Logging and monitoring failures | Structured logs with request_id; audit trail table; alerts and runbooks (phase 9). No tokens or PII in logs. |
| A10 SSRF | API makes outbound calls only to the configured JWKS URL; no user-supplied URLs are fetched. |

## Rate limiting

Per-user fixed window (`SANAD_RATE_LIMIT_PER_MINUTE`, default 120). Redis-backed in real
deployments so all replicas share the count. Exceeding it returns `429` + `Retry-After`.
The ingress adds a coarser per-IP limit in front.

## Secrets

- Never in Git. `.env` is git-ignored; `gitleaks` runs in pre-commit and CI.
- Kubernetes: Secrets created by the platform (External Secrets Operator / Sealed Secrets in SaaS,
  customer-managed on-prem). The Helm chart only references secret **names**.

## Local demo users (Keycloak, local only)

| User | Password | Role |
| --- | --- | --- |
| requester1 | requester1 | requester |
| agent1 | agent1pass | agent |
| manager1 | manager1pass | manager |

Keycloak admin console: http://localhost:8080 (admin / admin), local only.

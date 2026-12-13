# ADR-0005: Keycloak for identity (OIDC)

- **Status**: accepted
- **Date**: 2026-12-13

## Context

We need login, roles, and SSO with the customer's directory (Active Directory / LDAP is
common in government). It must work with **no internet**.

## Options considered

1. **Auth0 / Cognito / Entra ID**: managed, but cloud-only. Rules out air-gapped.
2. **Build our own auth**: high risk, high effort.
3. **Keycloak**: open source, OIDC/SAML, LDAP federation, runs in our cluster.

## Decision

Keycloak with a `sanad` realm. The web app uses Authorization Code + PKCE.
The API is a resource server: it validates JWT signature, issuer, audience and expiry
using Keycloak's JWKS (cached), and reads `tenant_id` and realm roles from claims.

## Consequences

- One more stateful component to operate and upgrade.
- Customers can federate their own AD via LDAP without code changes.
- The API never sees passwords.

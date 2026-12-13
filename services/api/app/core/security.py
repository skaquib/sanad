"""Authentication (who are you?) and authorization (what may you do?).

The API is an OAuth2 *resource server*. It never sees passwords. The browser logs in at
Keycloak and gets a signed JWT access token; we verify that token on every request:

1. signature: signed by Keycloak's private key (we check with the public key from JWKS)
2. issuer: `iss` is our Keycloak realm
3. audience: `aud` includes `sanad-api` (a token minted for another app is rejected)
4. expiry: `exp` in the future (short-lived tokens, about 5 min)
"""

import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

import httpx
import jwt
import structlog

from app.core.config import Settings
from app.core.errors import ForbiddenError, UnauthorizedError
from app.domain.enums import Role

log = structlog.get_logger(__name__)

JwksFetcher = Callable[[], Awaitable[dict[str, Any]]]


@dataclass(frozen=True, slots=True)
class Principal:
    subject: str  # stable user id (JWT "sub")
    username: str
    tenant_id: str
    roles: frozenset[Role] = field(default_factory=frozenset)

    def has_any(self, *roles: Role) -> bool:
        return Role.ADMIN in self.roles or bool(self.roles.intersection(roles))

    def require(self, *roles: Role) -> None:
        if not self.has_any(*roles):
            raise ForbiddenError(f"Requires one of roles: {', '.join(sorted(roles))}")


def dev_principal(tenant_id: str) -> Principal:
    """Fake user for local development only (guarded in Settings)."""
    return Principal(
        subject="dev-user",
        username="dev",
        tenant_id=tenant_id,
        roles=frozenset({Role.ADMIN}),
    )


class JWTVerifier:
    """Verifies Keycloak access tokens. Caches the JWKS and refreshes it on key rotation."""

    def __init__(self, settings: Settings, fetch_jwks: JwksFetcher | None = None) -> None:
        self.settings = settings
        self._fetch_jwks = fetch_jwks or self._http_fetch_jwks
        self._keys: dict[str, Any] = {}
        self._fetched_at = 0.0

    async def _http_fetch_jwks(self) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(self.settings.jwks_url)
            resp.raise_for_status()
            data: dict[str, Any] = resp.json()
            return data

    async def _load_keys(self, force: bool = False) -> None:
        stale = time.monotonic() - self._fetched_at > self.settings.jwks_cache_seconds
        if self._keys and not stale and not force:
            return
        jwks = await self._fetch_jwks()
        self._keys = {
            k["kid"]: jwt.PyJWK(k).key for k in jwks.get("keys", []) if k.get("use", "sig") == "sig"
        }
        self._fetched_at = time.monotonic()
        log.info("jwks_loaded", key_count=len(self._keys))

    async def _key_for(self, kid: str) -> Any:
        await self._load_keys()
        if kid not in self._keys:
            await self._load_keys(force=True)  # Keycloak rotated its keys
        if kid not in self._keys:
            raise UnauthorizedError("Unknown signing key")
        return self._keys[kid]

    async def verify(self, token: str) -> Principal:
        try:
            header = jwt.get_unverified_header(token)
            key = await self._key_for(header.get("kid", ""))
            claims = jwt.decode(
                token,
                key=key,
                algorithms=["RS256"],  # pin the algorithm: never trust the token's own "alg"
                audience=self.settings.oidc_audience,
                issuer=self.settings.oidc_issuer,
                leeway=30,
                options={"require": ["exp", "iat", "sub", "iss", "aud"]},
            )
        except jwt.PyJWTError as exc:
            raise UnauthorizedError(f"Invalid token: {exc}") from exc
        return self._to_principal(claims)

    def _to_principal(self, claims: dict[str, Any]) -> Principal:
        raw_roles = claims.get("realm_access", {}).get("roles", [])
        roles = frozenset(Role(r) for r in raw_roles if r in Role._value2member_map_)
        return Principal(
            subject=str(claims["sub"]),
            username=str(claims.get("preferred_username", claims["sub"])),
            tenant_id=str(claims.get("tenant_id") or self.settings.default_tenant),
            roles=roles,
        )

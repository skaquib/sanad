"""JWT verification tests with a locally generated RSA key: no Keycloak needed."""

import time
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.core.config import Settings
from app.core.errors import ForbiddenError, UnauthorizedError
from app.core.rate_limit import InMemoryRateLimiter
from app.core.security import JWTVerifier
from app.domain.enums import Role
from tests.conftest import make_principal

ISSUER = "http://kc.test/realms/sanad"
AUDIENCE = "sanad-api"


@pytest.fixture(scope="module")
def rsa_key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def verifier(rsa_key) -> JWTVerifier:
    jwk = jwt.algorithms.RSAAlgorithm.to_jwk(rsa_key.public_key(), as_dict=True)
    jwk.update({"kid": "key-1", "use": "sig", "alg": "RS256"})

    async def fetch() -> dict[str, Any]:
        return {"keys": [jwk]}

    settings = Settings(environment="test", oidc_issuer=ISSUER, oidc_audience=AUDIENCE)
    return JWTVerifier(settings, fetch_jwks=fetch)


def _token(key, **overrides: Any) -> str:
    now = int(time.time())
    claims = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "sub": "user-123",
        "preferred_username": "agent1",
        "tenant_id": "acme",
        "iat": now,
        "exp": now + 300,
        "realm_access": {"roles": ["agent", "offline_access"]},
    }
    claims.update(overrides)
    kid = claims.pop("_kid", "key-1")
    return jwt.encode(claims, key, algorithm="RS256", headers={"kid": kid})


async def test_valid_token_becomes_principal(verifier, rsa_key):
    p = await verifier.verify(_token(rsa_key))
    assert p.subject == "user-123"
    assert p.tenant_id == "acme"
    assert p.roles == frozenset({Role.AGENT})  # unknown Keycloak roles are ignored


@pytest.mark.parametrize(
    "overrides",
    [
        {"exp": int(time.time()) - 3600},  # expired
        {"aud": "some-other-app"},  # token minted for a different client
        {"iss": "http://evil.example/realms/sanad"},  # wrong issuer
        {"_kid": "unknown-key"},  # signed with a key we don't know
    ],
)
async def test_bad_tokens_are_rejected(verifier, rsa_key, overrides):
    with pytest.raises(UnauthorizedError):
        await verifier.verify(_token(rsa_key, **overrides))


async def test_token_signed_by_attacker_key_is_rejected(verifier):
    attacker = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with pytest.raises(UnauthorizedError):
        await verifier.verify(_token(attacker))


async def test_hs256_alg_confusion_attack_is_rejected(verifier):
    forged = jwt.encode({"sub": "x"}, "s" * 32, algorithm="HS256", headers={"kid": "key-1"})
    with pytest.raises(UnauthorizedError):
        await verifier.verify(forged)


def test_admin_passes_every_role_check():
    make_principal(Role.ADMIN).require(Role.MANAGER)


def test_missing_role_is_forbidden():
    with pytest.raises(ForbiddenError):
        make_principal(Role.REQUESTER).require(Role.MANAGER)


def test_dev_auth_mode_is_refused_in_production():
    with pytest.raises(ValueError, match="only allowed"):
        Settings(environment="production", auth_mode="dev")


async def test_rate_limiter_blocks_after_limit():
    limiter = InMemoryRateLimiter()
    results = [(await limiter.hit("u1", limit=3))[0] for _ in range(4)]
    assert results == [True, True, True, False]

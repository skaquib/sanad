"""Who is calling? The Principal is what every service method receives."""

from dataclasses import dataclass, field

from app.core.errors import ForbiddenError
from app.domain.enums import Role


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

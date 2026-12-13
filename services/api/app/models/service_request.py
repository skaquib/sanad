import uuid
from datetime import datetime

from sqlalchemy import Boolean, Enum, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TZDateTime, utcnow
from app.domain.enums import Category, Priority, Status


def _enum(e: type) -> Enum:
    # native_enum=False → VARCHAR + CHECK constraint. Adding a value later is a simple
    # migration, unlike Postgres native ENUM types which are painful to alter.
    return Enum(e, native_enum=False, length=20, values_callable=lambda x: [m.value for m in x])


class ServiceRequest(Base):
    __tablename__ = "service_requests"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False)
    reference: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    category: Mapped[Category] = mapped_column(_enum(Category), nullable=False)
    priority: Mapped[Priority] = mapped_column(_enum(Priority), nullable=False)
    status: Mapped[Status] = mapped_column(_enum(Status), nullable=False, default=Status.NEW)
    requester_name: Mapped[str] = mapped_column(String(120), nullable=False)
    requester_email: Mapped[str] = mapped_column(String(254), nullable=False)
    assignee_id: Mapped[str | None] = mapped_column(String(64))
    team: Mapped[str | None] = mapped_column(String(80))
    sla_due_at: Mapped[datetime] = mapped_column(TZDateTime, nullable=False)
    sla_breached: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    resolved_at: Mapped[datetime | None] = mapped_column(TZDateTime)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(TZDateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        TZDateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    # Optimistic locking: UPDATE ... WHERE id = ? AND version = <old>. If another transaction
    # changed the row first, 0 rows match and SQLAlchemy raises StaleDataError → HTTP 409.
    # version_id_generator=False: the service sets the new version itself (old + 1).
    __mapper_args__ = {"version_id_col": version, "version_id_generator": False}  # noqa: RUF012

    __table_args__ = (
        Index("uq_requests_tenant_reference", "tenant_id", "reference", unique=True),
        Index("ix_requests_tenant_status_due", "tenant_id", "status", "sla_due_at"),
    )


# Serves cursor pagination: WHERE tenant_id = ? AND (created_at, id) < (?, ?) ORDER BY ... DESC
Index(
    "ix_requests_tenant_created",
    ServiceRequest.tenant_id,
    ServiceRequest.created_at.desc(),
    ServiceRequest.id.desc(),
)

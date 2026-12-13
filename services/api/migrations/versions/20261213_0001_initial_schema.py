"""initial schema: service_requests, request_events

Revision ID: 0001
Revises:
Create Date: 2026-12-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CATEGORY = ("permit", "complaint", "maintenance", "inquiry")
PRIORITY = ("low", "medium", "high", "critical")
STATUS = ("new", "assigned", "in_progress", "on_hold", "resolved", "closed", "cancelled")


def _check(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


def upgrade() -> None:
    op.execute(sa.schema.CreateSequence(sa.Sequence("service_request_ref_seq")))

    op.create_table(
        "service_requests",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.String(64), nullable=False),
        sa.Column("reference", sa.String(32), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("category", sa.String(20), nullable=False),
        sa.Column("priority", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("requester_name", sa.String(120), nullable=False),
        sa.Column("requester_email", sa.String(254), nullable=False),
        sa.Column("assignee_id", sa.String(64)),
        sa.Column("team", sa.String(80)),
        sa.Column("sla_due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sla_breached", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(_check("category", CATEGORY), name="ck_service_requests_category"),
        sa.CheckConstraint(_check("priority", PRIORITY), name="ck_service_requests_priority"),
        sa.CheckConstraint(_check("status", STATUS), name="ck_service_requests_status"),
    )
    op.create_index(
        "uq_requests_tenant_reference", "service_requests", ["tenant_id", "reference"], unique=True
    )
    op.create_index(
        "ix_requests_tenant_status_due", "service_requests", ["tenant_id", "status", "sla_due_at"]
    )
    op.create_index(
        "ix_requests_tenant_created",
        "service_requests",
        ["tenant_id", sa.text("created_at DESC"), sa.text("id DESC")],
    )

    op.create_table(
        "request_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "request_id",
            sa.Uuid(),
            sa.ForeignKey("service_requests.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("tenant_id", sa.String(64), nullable=False),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("actor", sa.String(120), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_request_events_request_created", "request_events", ["request_id", "created_at"]
    )


def downgrade() -> None:
    op.drop_table("request_events")
    op.drop_table("service_requests")
    op.execute(sa.schema.DropSequence(sa.Sequence("service_request_ref_seq")))

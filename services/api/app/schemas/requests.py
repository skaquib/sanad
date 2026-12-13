import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.domain.enums import Category, Priority, Status


class ServiceRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=3, max_length=200)
    description: str = Field(default="", max_length=5000)
    category: Category
    priority: Priority
    requester_name: str = Field(min_length=1, max_length=120)
    requester_email: EmailStr
    team: str | None = Field(default=None, max_length=80)


class ServiceRequestUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    version: int
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    priority: Priority | None = None
    assignee_id: str | None = None
    team: str | None = Field(default=None, max_length=80)


class TransitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    to_status: Status
    version: int
    note: str | None = Field(default=None, max_length=1000)


class ServiceRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    reference: str
    title: str
    description: str
    category: Category
    priority: Priority
    status: Status
    requester_name: str
    requester_email: str
    assignee_id: str | None
    team: str | None
    sla_due_at: datetime
    sla_breached: bool
    resolved_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime


class ServiceRequestPage(BaseModel):
    items: list[ServiceRequestOut]
    next_cursor: str | None


class RequestEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_type: str
    actor: str
    payload: dict[str, Any]
    created_at: datetime


class RequestFilters(BaseModel):
    statuses: list[Status] | None = None
    priorities: list[Priority] | None = None
    category: Category | None = None
    q: str | None = None

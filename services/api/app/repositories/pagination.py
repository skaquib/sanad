"""Opaque cursor = base64(JSON(created_at, id)) of the last row on the page."""

import base64
import json
import uuid
from datetime import datetime

from app.core.errors import DomainError


class InvalidCursorError(DomainError):
    status, type_, title = 422, "invalid-cursor", "Cursor is malformed"


def encode_cursor(created_at: datetime, row_id: uuid.UUID) -> str:
    raw = json.dumps({"c": created_at.isoformat(), "i": str(row_id)}).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded))
        return datetime.fromisoformat(data["c"]), uuid.UUID(data["i"])
    except (ValueError, KeyError, TypeError) as exc:
        raise InvalidCursorError() from exc

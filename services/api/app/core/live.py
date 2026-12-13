"""Shared naming for the live-update fan-out (used by the API's SSE endpoint and the worker)."""


def live_channel(tenant_id: str) -> str:
    return f"sanad:live:{tenant_id}"

import uuid

import httpx

from app.api import deps
from app.domain.enums import Role
from tests.conftest import make_principal

BODY = {
    "title": "Broken streetlight on Corniche",
    "category": "maintenance",
    "priority": "high",
    "requester_name": "Fatima",
    "requester_email": "fatima@example.ae",
}


async def test_create_then_get(client):
    created = await client.post("/api/v1/requests", json=BODY)
    assert created.status_code == 201
    body = created.json()
    assert body["reference"].startswith("SR-")

    fetched = await client.get(f"/api/v1/requests/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["title"] == BODY["title"]


async def test_idempotent_retry_replays_response(client, harness):
    headers = {"Idempotency-Key": "abc-123"}
    first = await client.post("/api/v1/requests", json=BODY, headers=headers)
    second = await client.post("/api/v1/requests", json=BODY, headers=headers)

    assert first.json() == second.json()
    assert second.headers["idempotent-replayed"] == "true"
    assert len(harness.uow.requests.rows) == 1


async def test_validation_error_is_problem_json(client):
    resp = await client.post("/api/v1/requests", json={**BODY, "requester_email": "not-an-email"})
    assert resp.status_code == 422
    assert resp.headers["content-type"] == "application/problem+json"
    problem = resp.json()
    assert problem["type"].endswith("/validation-error")
    assert problem["request_id"]
    assert any("requester_email" in e["loc"] for e in problem["errors"])


async def test_unknown_fields_are_rejected(client):
    resp = await client.post("/api/v1/requests", json={**BODY, "is_admin": True})
    assert resp.status_code == 422


async def test_not_found_is_problem_json(client):
    resp = await client.get(f"/api/v1/requests/{uuid.uuid4()}")
    assert resp.status_code == 404
    assert resp.json()["title"] == "Resource not found"


async def test_stale_version_returns_409(client):
    rid = (await client.post("/api/v1/requests", json=BODY)).json()["id"]
    ok = await client.post(
        f"/api/v1/requests/{rid}/transitions", json={"to_status": "assigned", "version": 1}
    )
    assert ok.status_code == 200

    stale = await client.patch(f"/api/v1/requests/{rid}", json={"version": 1, "team": "roads"})
    assert stale.status_code == 409
    assert stale.json()["type"].endswith("/version-conflict")


async def test_invalid_transition_returns_409(client):
    rid = (await client.post("/api/v1/requests", json=BODY)).json()["id"]
    resp = await client.post(
        f"/api/v1/requests/{rid}/transitions", json={"to_status": "closed", "version": 1}
    )
    assert resp.status_code == 409


async def test_requester_cannot_read_analytics(client, harness):
    harness.principal = make_principal(Role.REQUESTER)
    resp = await client.get("/api/v1/analytics/summary")
    assert resp.status_code == 403


async def test_cursor_pagination_over_http(client):
    for i in range(5):
        await client.post("/api/v1/requests", json={**BODY, "title": f"Request {i:02d}"})
    page1 = (await client.get("/api/v1/requests", params={"limit": 3})).json()
    page2 = (
        await client.get("/api/v1/requests", params={"limit": 3, "cursor": page1["next_cursor"]})
    ).json()
    assert len(page1["items"]) == 3
    assert len(page2["items"]) == 2
    assert page2["next_cursor"] is None


async def test_bad_cursor_is_422(client):
    resp = await client.get("/api/v1/requests", params={"cursor": "%%%garbage"})
    assert resp.status_code == 422


async def test_rate_limit_returns_429_with_retry_after(client, harness):
    harness.settings.rate_limit_per_minute = 2
    codes = [(await client.get("/api/v1/requests")).status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    last = await client.get("/api/v1/requests")
    assert int(last.headers["retry-after"]) > 0


async def test_security_and_tracing_headers(client):
    resp = await client.get("/api/v1/requests", headers={"X-Request-ID": "trace-me-123"})
    assert resp.headers["x-request-id"] == "trace-me-123"
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["cache-control"] == "no-store"


async def test_missing_token_is_401_in_oidc_mode(harness):
    del harness.app.dependency_overrides[deps.get_principal]  # use the real auth dependency
    transport = httpx.ASGITransport(app=harness.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        resp = await c.get("/api/v1/requests")
    assert resp.status_code == 401
    assert resp.headers["www-authenticate"] == "Bearer"


async def test_metrics_use_route_templates_not_raw_ids(client):
    rid = (await client.post("/api/v1/requests", json=BODY)).json()["id"]
    await client.get(f"/api/v1/requests/{rid}")
    text = (await client.get("/metrics")).text
    assert 'route="/api/v1/requests/{request_id}"' in text
    assert rid not in text  # a raw id as a label would explode metric cardinality
    assert "sanad_requests_created_total" in text

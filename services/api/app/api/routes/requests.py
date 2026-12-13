import uuid
from typing import Annotated

from fastapi import APIRouter, Header, Query, status
from fastapi.responses import JSONResponse

from app.api.deps import PrincipalDep, RequestServiceDep
from app.domain.enums import Category, Priority, Status
from app.schemas.requests import (
    RequestEventOut,
    RequestFilters,
    ServiceRequestCreate,
    ServiceRequestOut,
    ServiceRequestPage,
    ServiceRequestUpdate,
    TransitionRequest,
)

router = APIRouter(prefix="/api/v1/requests", tags=["requests"])


@router.get("", response_model=ServiceRequestPage, operation_id="listRequests")
async def list_requests(
    principal: PrincipalDep,
    service: RequestServiceDep,
    status_: Annotated[list[Status] | None, Query(alias="status")] = None,
    priority: Annotated[list[Priority] | None, Query()] = None,
    category: Category | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    cursor: str | None = None,
) -> ServiceRequestPage:
    filters = RequestFilters(statuses=status_, priorities=priority, category=category, q=q)
    items, next_cursor = await service.search(principal, filters, limit, cursor)
    return ServiceRequestPage(
        items=[ServiceRequestOut.model_validate(i) for i in items], next_cursor=next_cursor
    )


@router.post(
    "",
    response_model=ServiceRequestOut,
    status_code=status.HTTP_201_CREATED,
    operation_id="createRequest",
)
async def create_request(
    body: ServiceRequestCreate,
    principal: PrincipalDep,
    service: RequestServiceDep,
    idempotency_key: Annotated[str | None, Header(max_length=100)] = None,
) -> JSONResponse:
    payload, replayed = await service.create_idempotent(principal, body, idempotency_key)
    headers = {"Idempotent-Replayed": "true"} if replayed else None
    return JSONResponse(payload, status_code=status.HTTP_201_CREATED, headers=headers)


@router.get("/{request_id}", response_model=ServiceRequestOut, operation_id="getRequest")
async def get_request(
    request_id: uuid.UUID, principal: PrincipalDep, service: RequestServiceDep
) -> ServiceRequestOut:
    return ServiceRequestOut.model_validate(await service.get(principal, request_id))


@router.patch("/{request_id}", response_model=ServiceRequestOut, operation_id="updateRequest")
async def update_request(
    request_id: uuid.UUID,
    body: ServiceRequestUpdate,
    principal: PrincipalDep,
    service: RequestServiceDep,
) -> ServiceRequestOut:
    return ServiceRequestOut.model_validate(await service.update(principal, request_id, body))


@router.post(
    "/{request_id}/transitions",
    response_model=ServiceRequestOut,
    operation_id="transitionRequest",
)
async def transition_request(
    request_id: uuid.UUID,
    body: TransitionRequest,
    principal: PrincipalDep,
    service: RequestServiceDep,
) -> ServiceRequestOut:
    return ServiceRequestOut.model_validate(await service.transition(principal, request_id, body))


@router.get(
    "/{request_id}/events",
    response_model=list[RequestEventOut],
    operation_id="listRequestEvents",
)
async def list_request_events(
    request_id: uuid.UUID, principal: PrincipalDep, service: RequestServiceDep
) -> list[RequestEventOut]:
    events = await service.list_events(principal, request_id)
    return [RequestEventOut.model_validate(e) for e in events]

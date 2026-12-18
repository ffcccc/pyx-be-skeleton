from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.dependencies import get_current_active_user, get_item_service, get_tenant_context
from app.core.tenant import TenantContext
from app.features.items.schemas import ItemCreate, ItemResponse
from app.features.items.service import ItemService
from app.features.users.models import User

router = APIRouter(prefix="/items", tags=["items"])


@router.post("", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
def create_item(
    payload: ItemCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    context: Annotated[TenantContext, Depends(get_tenant_context)],
    service: Annotated[ItemService, Depends(get_item_service)],
):
    return service.create(context, payload)


@router.get("", response_model=list[ItemResponse])
def list_items(
    current_user: Annotated[User, Depends(get_current_active_user)],
    context: Annotated[TenantContext, Depends(get_tenant_context)],
    service: Annotated[ItemService, Depends(get_item_service)],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return service.list(context, limit, offset)


@router.get("/{item_id}", response_model=ItemResponse)
def get_item(
    item_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
    context: Annotated[TenantContext, Depends(get_tenant_context)],
    service: Annotated[ItemService, Depends(get_item_service)],
):
    return service.get(context, item_id)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(
    item_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
    context: Annotated[TenantContext, Depends(get_tenant_context)],
    service: Annotated[ItemService, Depends(get_item_service)],
):
    service.delete(context, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.dependencies import get_current_active_user, get_item_service
from app.features.items.schemas import ItemCreate, ItemResponse
from app.features.items.service import ItemService
from app.features.users.models import User

router = APIRouter(prefix="/items", tags=["items"])


@router.post("", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
def create_item(
    payload: ItemCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    service: Annotated[ItemService, Depends(get_item_service)],
):
    return service.create(current_user.id, payload)


@router.get("", response_model=list[ItemResponse])
def list_items(
    current_user: Annotated[User, Depends(get_current_active_user)],
    service: Annotated[ItemService, Depends(get_item_service)],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return service.list(current_user.id, limit, offset)


@router.get("/{item_id}", response_model=ItemResponse)
def get_item(
    item_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
    service: Annotated[ItemService, Depends(get_item_service)],
):
    return service.get(current_user.id, item_id)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(
    item_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
    service: Annotated[ItemService, Depends(get_item_service)],
):
    service.delete(current_user.id, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

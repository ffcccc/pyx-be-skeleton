from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_current_active_user, get_organization_service
from app.features.organizations.schemas import OrganizationCreate, OrganizationResponse
from app.features.organizations.service import OrganizationService
from app.features.users.models import User

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("", response_model=list[OrganizationResponse])
def list_organizations(
    current_user: Annotated[User, Depends(get_current_active_user)],
    service: Annotated[OrganizationService, Depends(get_organization_service)],
):
    return service.list_for_user(current_user.id)


@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    service: Annotated[OrganizationService, Depends(get_organization_service)],
):
    return service.create_for_user(current_user.id, payload.name)

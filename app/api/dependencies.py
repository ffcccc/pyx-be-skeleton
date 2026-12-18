from typing import Annotated

from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, InactiveUser, ResourceNotFound
from app.core.security import decode_access_token
from app.core.tenant import TenantContext
from app.features.items.repository import ItemRepository
from app.features.items.service import ItemService
from app.features.organizations.repository import OrganizationRepository
from app.features.organizations.service import OrganizationService
from app.features.users.models import User
from app.features.users.repository import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)


def get_user_repository(db: Annotated[Session, Depends(get_db)]) -> UserRepository:
    return UserRepository(db)


def get_item_repository(db: Annotated[Session, Depends(get_db)]) -> ItemRepository:
    return ItemRepository(db)


def get_organization_repository(
    db: Annotated[Session, Depends(get_db)],
) -> OrganizationRepository:
    return OrganizationRepository(db)


def get_organization_service(
    db: Annotated[Session, Depends(get_db)],
) -> OrganizationService:
    return OrganizationService(OrganizationRepository(db), db)


def get_item_service(
    db: Annotated[Session, Depends(get_db)],
) -> ItemService:
    return ItemService(ItemRepository(db), db)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    users: Annotated[UserRepository, Depends(get_user_repository)],
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        user_id = decode_access_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = users.get_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    if not current_user.is_active:
        raise InactiveUser("User account is inactive")
    return current_user


def get_tenant_context(
    current_user: Annotated[User, Depends(get_current_active_user)],
    organizations: Annotated[OrganizationRepository, Depends(get_organization_repository)],
    x_organization_id: Annotated[int | None, Header()] = None,
) -> TenantContext:
    memberships = organizations.list_memberships_for_user(current_user.id)
    if x_organization_id is None:
        if len(memberships) != 1:
            raise HTTPException(
                status_code=400,
                detail="X-Organization-ID is required when the user has multiple organizations",
            )
        membership = memberships[0]
    else:
        membership = organizations.get_membership(current_user.id, x_organization_id)

    if (
        membership is None
        or membership.status != "active"
        or not membership.organization.is_active
    ):
        raise ResourceNotFound("Organization not found")

    return TenantContext(
        organization_id=membership.organization_id,
        user_id=current_user.id,
        membership_role=membership.role,
    )


def require_admin(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    if current_user.role != "admin":
        raise ForbiddenError("Admin privileges are required")
    return current_user


def get_request_id(
    x_request_id: Annotated[str | None, Header()] = None,
) -> str | None:
    return x_request_id

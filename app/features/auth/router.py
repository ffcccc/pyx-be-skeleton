from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_organization_service, get_user_repository
from app.core.database import get_db
from app.features.auth.schemas import LoginRequest, RegisterRequest, TokenResponse
from app.features.auth.service import AuthService
from app.features.organizations.service import OrganizationService
from app.features.users.repository import UserRepository
from app.features.users.schemas import UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


def get_auth_service(
    db: Annotated[Session, Depends(get_db)],
    users: Annotated[UserRepository, Depends(get_user_repository)],
    organizations: Annotated[OrganizationService, Depends(get_organization_service)],
) -> AuthService:
    return AuthService(users, db, organizations)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
):
    return service.register(payload)


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
):
    return TokenResponse(access_token=service.authenticate(payload.username, payload.password))

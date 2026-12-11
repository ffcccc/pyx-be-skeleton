from typing import Annotated

from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, InactiveUser
from app.core.security import decode_access_token
from app.features.items.repository import ItemRepository
from app.features.items.service import ItemService
from app.features.users.models import User
from app.features.users.repository import UserRepository
from app.features.users.service import UserService

bearer_scheme = HTTPBearer(auto_error=False)


def get_user_repository(db: Annotated[Session, Depends(get_db)]) -> UserRepository:
    return UserRepository(db)


def get_item_repository(db: Annotated[Session, Depends(get_db)]) -> ItemRepository:
    return ItemRepository(db)


def get_user_service(
    db: Annotated[Session, Depends(get_db)],
) -> UserService:
    return UserService(UserRepository(db), db)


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

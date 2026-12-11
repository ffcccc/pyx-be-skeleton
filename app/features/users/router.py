from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_active_user
from app.features.users.models import User
from app.features.users.schemas import UserResponse

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserResponse)
def me(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return current_user

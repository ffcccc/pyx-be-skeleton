from fastapi import APIRouter

from app.features.auth.router import router as auth_router
from app.features.items.router import router as items_router
from app.features.organizations.router import router as organizations_router
from app.features.users.router import router as users_router

api_router = APIRouter(prefix="/api/v1")


@api_router.get("/health/live", tags=["health"])
def liveness() -> dict[str, str]:
    return {"status": "ok"}


api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(organizations_router)
api_router.include_router(items_router)

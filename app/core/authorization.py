from app.core.exceptions import ForbiddenError
from app.core.tenant import TenantContext


def require_permission(context: TenantContext, permission: str) -> None:
    """Enforce a permission resolved from the caller's active organization membership."""
    if permission not in context.permissions:
        raise ForbiddenError("You do not have permission to perform this action")

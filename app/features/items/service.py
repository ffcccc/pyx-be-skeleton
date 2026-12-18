from sqlalchemy.orm import Session

from app.core.authorization import require_permission
from app.core.exceptions import ResourceNotFound
from app.core.tenant import TenantContext
from app.features.items.models import Item
from app.features.items.repository import ItemRepository
from app.features.items.schemas import ItemCreate


class ItemService:
    def __init__(self, items: ItemRepository, db: Session):
        self.items = items
        self.db = db

    def create(self, context: TenantContext, data: ItemCreate) -> Item:
        require_permission(context, "items.create")
        item = self.items.create(
            Item(
                owner_id=context.user_id,
                organization_id=context.organization_id,
                **data.model_dump(),
            )
        )
        self.db.commit()
        self.db.refresh(item)
        return item

    def list(self, context: TenantContext, limit: int, offset: int) -> list[Item]:
        require_permission(context, "items.read")
        return self.items.list_owned(
            owner_id=context.user_id,
            organization_id=context.organization_id,
            limit=limit,
            offset=offset,
        )

    def get(self, context: TenantContext, item_id: int) -> Item:
        require_permission(context, "items.read")
        item = self.items.get_owned(
            item_id=item_id,
            owner_id=context.user_id,
            organization_id=context.organization_id,
        )
        if item is None:
            raise ResourceNotFound("Item not found")
        return item

    def delete(self, context: TenantContext, item_id: int) -> None:
        require_permission(context, "items.delete")
        item = self.items.get_owned(
            item_id=item_id,
            owner_id=context.user_id,
            organization_id=context.organization_id,
        )
        if item is None:
            raise ResourceNotFound("Item not found")
        self.items.delete(item)
        self.db.commit()

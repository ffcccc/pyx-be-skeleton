from sqlalchemy.orm import Session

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
        return self.items.list_owned(
            owner_id=context.user_id,
            organization_id=context.organization_id,
            limit=limit,
            offset=offset,
        )

    def get(self, context: TenantContext, item_id: int) -> Item:
        item = self.items.get_owned(
            item_id=item_id,
            owner_id=context.user_id,
            organization_id=context.organization_id,
        )
        if item is None:
            raise ResourceNotFound("Item not found")
        return item

    def delete(self, context: TenantContext, item_id: int) -> None:
        item = self.get(context, item_id)
        self.items.delete(item)
        self.db.commit()

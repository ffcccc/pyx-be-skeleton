from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.items.models import Item


class ItemRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, item: Item) -> Item:
        self.db.add(item)
        return item

    def get_owned(self, item_id: int, owner_id: int) -> Item | None:
        return self.db.scalar(
            select(Item).where(Item.id == item_id, Item.owner_id == owner_id)
        )

    def list_owned(self, owner_id: int, limit: int, offset: int) -> list[Item]:
        return list(
            self.db.scalars(
                select(Item)
                .where(Item.owner_id == owner_id)
                .order_by(Item.id.desc())
                .limit(limit)
                .offset(offset)
            )
        )

    def delete(self, item: Item) -> None:
        self.db.delete(item)

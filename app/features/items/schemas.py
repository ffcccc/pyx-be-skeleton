from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=5000)
    price_cents: int = Field(ge=0)
    tax: Decimal | None = Field(default=None, ge=0, le=100, decimal_places=2)


class ItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    organization_id: int
    name: str
    description: str | None
    price_cents: int
    tax: Decimal | None

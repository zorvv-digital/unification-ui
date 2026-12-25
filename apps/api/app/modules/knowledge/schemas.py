from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints

from app.core.schemas import Text

# Money as text, not a number. Why: no rounding mistakes.
Price = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
LongText = Annotated[str, StringConstraints(max_length=2000)]


class Product(BaseModel):
    id: UUID
    name: str
    price_aed: Decimal | None
    description: str | None
    category: str | None
    image_url: str | None
    enabled: bool


class NewProduct(BaseModel):
    name: Text(200)
    price_aed: Price | None = None
    description: LongText | None = None
    category: Text(100) | None = None
    enabled: bool = True


class ProductChange(BaseModel):
    """Only the changed ones; `null` empties a field."""

    name: Text(200) | None = None
    price_aed: Price | None = None
    description: LongText | None = None
    category: Text(100) | None = None
    enabled: bool | None = None


class ImportStarted(BaseModel):
    import_id: UUID


class ProductImport(BaseModel):
    class RowError(BaseModel):
        row: int
        reason: str

    status: Literal["running", "done", "failed"]
    created: int
    updated: int
    failed: int
    errors: list[RowError]


class File(BaseModel):
    id: UUID
    name: str
    mime: str
    size_bytes: int
    url: str
    created_at: datetime


class FileChange(BaseModel):
    name: Text(120)


class Instruction(BaseModel):
    id: UUID
    name: str
    description: str
    body: str
    updated_at: datetime


class NewInstruction(BaseModel):
    name: Text(80)
    description: Text(300)
    body: Text(20000)


class InstructionChange(BaseModel):
    name: Text(80) | None = None
    description: Text(300) | None = None
    body: Text(20000) | None = None


class Offer(BaseModel):
    id: UUID
    title: str
    description: str
    discount_type: Literal["percent", "aed"]
    discount_value: Decimal
    valid_from: date
    valid_to: date
    policy: str | None
    all_products: bool
    product_ids: list[UUID]
    enabled: bool
    status: Literal["active", "scheduled", "expired", "off"]


class NewOffer(BaseModel):
    title: Text(120)
    description: LongText = ""
    discount_type: Literal["percent", "aed"]
    discount_value: Price
    valid_from: date | None = None
    """Left out = today."""
    valid_to: date
    policy: LongText | None = None
    all_products: bool = True
    product_ids: list[UUID] = []
    """Used when `all_products` is false."""
    enabled: bool = True


class OfferChange(BaseModel):
    title: Text(120) | None = None
    description: LongText | None = None
    discount_type: Literal["percent", "aed"] | None = None
    discount_value: Price | None = None
    valid_from: date | None = None
    valid_to: date | None = None
    policy: LongText | None = None
    all_products: bool | None = None
    product_ids: list[UUID] | None = None
    enabled: bool | None = None

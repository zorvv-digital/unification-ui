from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.models import CreatedAt, Id, Time, WorkspaceId


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        Index("ix_products_name", "workspace_id", "name", "id"),
        Index(
            "ix_products_search",
            "name",
            "category",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops", "category": "gin_trgm_ops"},
        ),
    )

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    name: Mapped[str]
    price_aed: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    description: Mapped[str | None]
    category: Mapped[str | None]
    image_key: Mapped[str | None]
    enabled: Mapped[bool] = mapped_column(server_default=text("true"))
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[Time] = mapped_column(server_default=func.now(), onupdate=func.now())


class ProductImport(Base):
    __tablename__ = "product_imports"
    __table_args__ = (CheckConstraint("status IN ('running', 'done', 'failed')", name="status"),)

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    # The uploaded file, until the job has read it.
    storage_key: Mapped[str]
    status: Mapped[str] = mapped_column(server_default="running")
    created: Mapped[int] = mapped_column(server_default=text("0"))
    updated: Mapped[int] = mapped_column(server_default=text("0"))
    failed: Mapped[int] = mapped_column(server_default=text("0"))
    errors: Mapped[list[dict]] = mapped_column(JSONB, server_default=text("'[]'"))
    created_at: Mapped[CreatedAt]


class File(Base):
    __tablename__ = "files"

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    name: Mapped[str]
    storage_key: Mapped[str]
    mime: Mapped[str]
    size_bytes: Mapped[int]
    uploaded_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[CreatedAt]


class Instruction(Base):
    __tablename__ = "instructions"
    __table_args__ = (
        Index("uq_instructions_name", "workspace_id", text("lower(name)"), unique=True),
    )

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    name: Mapped[str]
    description: Mapped[str]
    body: Mapped[str]
    updated_at: Mapped[Time] = mapped_column(server_default=func.now(), onupdate=func.now())


class Offer(Base):
    __tablename__ = "offers"
    __table_args__ = (
        CheckConstraint("discount_type IN ('percent', 'aed')", name="discount_type"),
        CheckConstraint("valid_to >= valid_from", name="dates"),
    )

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    title: Mapped[str]
    description: Mapped[str]
    discount_type: Mapped[str]
    discount_value: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    valid_from: Mapped[date]
    valid_to: Mapped[date]
    policy: Mapped[str | None]
    all_products: Mapped[bool] = mapped_column(server_default=text("true"))
    enabled: Mapped[bool] = mapped_column(server_default=text("true"))
    created_at: Mapped[CreatedAt]


class OfferProduct(Base):
    __tablename__ = "offer_products"

    offer_id: Mapped[UUID] = mapped_column(
        ForeignKey("offers.id", ondelete="CASCADE"), primary_key=True
    )
    product_id: Mapped[UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), primary_key=True, index=True
    )

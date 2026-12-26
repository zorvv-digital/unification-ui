from collections.abc import Sequence
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_storage
from app.core.config import get_settings
from app.core.errors import not_found
from app.core.files import check_upload, stored
from app.core.paging import cut_page, page_query
from app.core.schemas import Page, changes
from app.modules.knowledge.models import Product
from app.modules.knowledge.schemas import NewProduct, ProductChange
from app.modules.knowledge.schemas import Product as ProductOut
from app.modules.plans.service import register_counter, require_limit


async def count_products(session: AsyncSession, workspace_id: UUID) -> int:
    return await session.scalar(select(func.count()).where(Product.workspace_id == workspace_id))


register_counter("products", count_products)


def _out(product: Product) -> ProductOut:
    return ProductOut(
        id=product.id,
        name=product.name,
        price_aed=product.price_aed,
        description=product.description,
        category=product.category,
        image_url=get_storage().url(product.image_key) if product.image_key else None,
        enabled=product.enabled,
    )


async def _find(session: AsyncSession, workspace_id: UUID, product_id: UUID) -> Product:
    product = await session.scalar(
        select(Product).where(Product.id == product_id, Product.workspace_id == workspace_id)
    )
    if product is None:
        raise not_found()
    return product


def _looks_like(q: str) -> ColumnElement[bool]:
    """T1: part of the name or category, or a word that looks like it."""
    columns = (Product.name, func.coalesce(Product.category, ""))
    likeness = get_settings().search_similarity
    return or_(
        *(column.icontains(q, autoescape=True) for column in columns),
        *(func.word_similarity(q, column) >= likeness for column in columns),
    )


async def list_products(
    session: AsyncSession,
    workspace_id: UUID,
    q: str | None,
    category: str | None,
    cursor: str | None,
) -> Page[ProductOut]:
    query = select(Product).where(Product.workspace_id == workspace_id)
    if q:
        query = query.where(_looks_like(q))
    if category:
        query = query.where(Product.category == category)
    rows = (await session.scalars(page_query(query, Product.name, Product.id, cursor))).all()
    rows, next_cursor = cut_page(rows, lambda product: (product.name, product.id))
    return Page(items=[_out(product) for product in rows], next_cursor=next_cursor)


async def add_product(session: AsyncSession, workspace_id: UUID, new: NewProduct) -> ProductOut:
    await require_limit(session, workspace_id, "products")
    product = Product(workspace_id=workspace_id, **new.model_dump())
    session.add(product)
    await session.commit()
    await session.refresh(product)  # the price as saved: 2 decimals
    return _out(product)


async def change_product(
    session: AsyncSession, workspace_id: UUID, product_id: UUID, change: ProductChange
) -> ProductOut:
    product = await _find(session, workspace_id, product_id)
    for name, value in changes(change, "name", "enabled").items():
        setattr(product, name, value)
    await session.commit()
    await session.refresh(product)
    return _out(product)


async def delete_product(session: AsyncSession, workspace_id: UUID, product_id: UUID) -> None:
    product = await _find(session, workspace_id, product_id)
    await session.delete(product)
    await session.commit()
    if product.image_key:
        await get_storage().delete(product.image_key)


async def set_image(
    session: AsyncSession, workspace_id: UUID, product_id: UUID, upload: UploadFile
) -> ProductOut:
    product = await _find(session, workspace_id, product_id)
    file = await check_upload(upload, images_only=True)
    old_key = product.image_key
    async with stored(workspace_id, file.data, file.mime) as key:
        product.image_key = key
        await session.commit()
    if old_key:
        await get_storage().delete(old_key)
    return _out(product)


# For the AI: a product that is off doesn't exist


async def search_enabled_products(
    session: AsyncSession, workspace_id: UUID, q: str, category: str | None, limit: int
) -> Sequence[Product]:
    """Best match first."""
    query = select(Product).where(Product.workspace_id == workspace_id, Product.enabled)
    if q := q.strip():
        query = query.where(_looks_like(q)).order_by(
            Product.name.icontains(q, autoescape=True).desc(),
            func.word_similarity(q, Product.name).desc(),
        )
    if category:
        query = query.where(func.lower(Product.category) == func.lower(category))
    return (await session.scalars(query.order_by(Product.name, Product.id).limit(limit))).all()


async def find_enabled_product(
    session: AsyncSession, workspace_id: UUID, product_id: UUID
) -> Product | None:
    return await session.scalar(
        select(Product).where(
            Product.id == product_id, Product.workspace_id == workspace_id, Product.enabled
        )
    )

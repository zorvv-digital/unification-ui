from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import delete, exists, or_, select
from sqlalchemy.dialects.postgresql import aggregate_order_by, array_agg
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import not_found, validation_error
from app.core.schemas import Page, changes
from app.modules.identity.models import Workspace
from app.modules.knowledge.models import Offer, OfferProduct, Product
from app.modules.knowledge.schemas import NewOffer, OfferChange
from app.modules.knowledge.schemas import Offer as OfferOut


def today_in(timezone: str, now: datetime | None = None) -> date:
    """An offer starts and ends with the day of the business, not of the server."""
    return (now or datetime.now(UTC)).astimezone(ZoneInfo(timezone)).date()


def offer_status(enabled: bool, valid_from: date, valid_to: date, today: date) -> str:
    if not enabled:
        return "off"
    if today < valid_from:
        return "scheduled"
    return "active" if today <= valid_to else "expired"


def _out(offer: Offer, product_ids: list[UUID], today: date) -> OfferOut:
    return OfferOut(
        id=offer.id,
        title=offer.title,
        description=offer.description,
        discount_type=offer.discount_type,
        discount_value=offer.discount_value,
        valid_from=offer.valid_from,
        valid_to=offer.valid_to,
        policy=offer.policy,
        all_products=offer.all_products,
        product_ids=product_ids,
        enabled=offer.enabled,
        status=offer_status(offer.enabled, offer.valid_from, offer.valid_to, today),
    )


async def _find(session: AsyncSession, workspace_id: UUID, offer_id: UUID) -> Offer:
    offer = await session.scalar(
        select(Offer).where(Offer.id == offer_id, Offer.workspace_id == workspace_id)
    )
    if offer is None:
        raise not_found()
    return offer


async def list_offers(session: AsyncSession, workspace: Workspace) -> Page[OfferOut]:
    products = (
        select(array_agg(OfferProduct.product_id))
        .where(OfferProduct.offer_id == Offer.id)
        .scalar_subquery()
    )
    rows = await session.execute(
        select(Offer, products)
        .where(Offer.workspace_id == workspace.id)
        .order_by(Offer.valid_to.desc(), Offer.id)
    )
    today = today_in(workspace.timezone)
    return Page(items=[_out(offer, ids or [], today) for offer, ids in rows], next_cursor=None)


async def add_offer(session: AsyncSession, workspace: Workspace, new: NewOffer) -> OfferOut:
    values = new.model_dump(exclude={"product_ids"})
    values["valid_from"] = values["valid_from"] or today_in(workspace.timezone)
    offer = Offer(workspace_id=workspace.id, **values)
    return await _save(session, workspace, offer, new.product_ids)


async def change_offer(
    session: AsyncSession, workspace: Workspace, offer_id: UUID, change: OfferChange
) -> OfferOut:
    offer = await _find(session, workspace.id, offer_id)
    # Everything but the policy must have a value.
    values = changes(change, *(OfferChange.model_fields.keys() - {"policy"}))
    product_ids = values.pop("product_ids", None)
    if product_ids is None:
        product_ids = list(
            await session.scalars(
                select(OfferProduct.product_id).where(OfferProduct.offer_id == offer.id)
            )
        )
    for name, value in values.items():
        setattr(offer, name, value)
    return await _save(session, workspace, offer, product_ids)


async def _save(
    session: AsyncSession, workspace: Workspace, offer: Offer, product_ids: list[UUID]
) -> OfferOut:
    if offer.valid_to < offer.valid_from:
        raise validation_error({"valid_to": "The end date must be after the start date."})
    if not offer.discount_value:
        raise validation_error({"discount_value": "The discount must be more than 0."})
    if offer.discount_type == "percent" and offer.discount_value > 100:
        raise validation_error({"discount_value": "The discount can't be more than 100%."})
    product_ids = [] if offer.all_products else list(dict.fromkeys(product_ids))
    if not offer.all_products:
        found = await session.scalars(
            select(Product.id).where(
                Product.id.in_(product_ids), Product.workspace_id == workspace.id
            )
        )
        if not product_ids or set(found) != set(product_ids):
            raise validation_error({"product_ids": "Choose products from your list."})

    session.add(offer)
    await session.flush()
    await session.execute(delete(OfferProduct).where(OfferProduct.offer_id == offer.id))
    session.add_all(OfferProduct(offer_id=offer.id, product_id=id) for id in product_ids)
    await session.commit()
    offer.discount_value = offer.discount_value.quantize(Decimal("0.01"))
    return _out(offer, product_ids, today_in(workspace.timezone))


async def delete_offer(session: AsyncSession, workspace_id: UUID, offer_id: UUID) -> None:
    await session.delete(await _find(session, workspace_id, offer_id))
    await session.commit()


async def find_active_offers(
    session: AsyncSession, workspace_id: UUID, timezone: str, product_id: UUID | None
) -> list[tuple[Offer, list[str]]]:
    """For the AI: on and valid today, with the names of the products it is for. A product that is
    off doesn't exist, and neither does an offer that is only for such products."""
    today = today_in(timezone)
    products = (
        select(array_agg(aggregate_order_by(Product.name, Product.name)))
        .join(OfferProduct, OfferProduct.product_id == Product.id)
        .where(OfferProduct.offer_id == Offer.id, Product.enabled)
        .correlate(Offer)
        .scalar_subquery()
    )
    query = select(Offer, products).where(
        Offer.workspace_id == workspace_id,
        Offer.enabled,
        Offer.valid_from <= today,
        Offer.valid_to >= today,
        or_(Offer.all_products, products.is_not(None)),
    )
    if product_id:
        enabled = exists().where(
            Product.id == product_id, Product.workspace_id == workspace_id, Product.enabled
        )
        included = exists().where(
            OfferProduct.offer_id == Offer.id, OfferProduct.product_id == product_id
        )
        query = query.where(enabled, or_(Offer.all_products, included))
    rows = await session.execute(query.order_by(Offer.valid_to, Offer.id))
    return [(offer, names or []) for offer, names in rows]

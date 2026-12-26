"""What contacts and inbox show of the tags. Only its tables, so nothing imports in a circle."""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy import ColumnElement, Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.contacts.models import Contact
from app.modules.contacts.schemas import Tag as TagOut
from app.modules.tagging.models import ContactTag, Tag


async def tags_of(
    session: AsyncSession, contacts: Collection[UUID] | Select[tuple[Contact]]
) -> dict[UUID, list[TagOut]]:
    """By name. Contacts without a tag are left out. For very many contacts give their query: a
    list of ids has a limit."""
    if isinstance(contacts, Select):
        contacts = contacts.with_only_columns(Contact.id)
    rows = await session.execute(
        select(ContactTag, Tag)
        .join(Tag)
        .where(ContactTag.contact_id.in_(contacts))
        .order_by(func.lower(Tag.name))
    )
    found: dict[UUID, list[TagOut]] = {}
    for link, tag in rows:
        shown = TagOut(id=tag.id, name=tag.name, color=tag.color, ai=link.source == "ai")
        found.setdefault(link.contact_id, []).append(shown)
    return found


def has_tag(tag_id: UUID) -> ColumnElement[bool]:
    """A filter for contacts. A tag of another business finds nobody."""
    return Contact.id.in_(select(ContactTag.contact_id).where(ContactTag.tag_id == tag_id))

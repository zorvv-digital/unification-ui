from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import not_found, validation_error
from app.core.schemas import changes
from app.modules.contacts.models import Contact
from app.modules.contacts.schemas import Contact as ContactOut
from app.modules.contacts.service import find_contact, get_contact
from app.modules.identity.access import Access
from app.modules.identity.models import Workspace
from app.modules.inbox.links import contact_changed
from app.modules.plans.service import get_limit, register_counter, require_limit
from app.modules.tagging.models import ContactTag, ContactTagBlock, Tag
from app.modules.tagging.schemas import ManagedTag, NewTag, TagChange, TaggingSettings, Tags
from app.realtime.hub import publish


async def _count(session: AsyncSession, workspace_id: UUID) -> int:
    return await session.scalar(select(func.count(Tag.id)).where(Tag.workspace_id == workspace_id))


register_counter("tags", _count)


# Examples, so that a new business understands tags at once. They change or delete them.
DEFAULT_TAGS = [
    ("Electronics", "Phones, laptops, TVs, headphones and other devices, and what goes with them."),
    ("Fashion", "Clothes, shoes, bags, watches and jewellery."),
    ("Home", "Furniture, kitchen, decoration and other things for the house."),
]


def add_default_tags(session: AsyncSession, workspace: Workspace) -> None:
    """Part of the caller's transaction."""
    for (name, description), color in zip(DEFAULT_TAGS, ("blue", "pink", "green"), strict=True):
        session.add(Tag(workspace_id=workspace.id, name=name, description=description, color=color))


# The tags of the business


async def list_tags(session: AsyncSession, workspace: Workspace) -> Tags:
    contacts = (
        select(func.count())
        .select_from(ContactTag)
        .join(Contact)
        .where(ContactTag.tag_id == Tag.id, Contact.hidden_at.is_(None))
        .correlate(Tag)
        .scalar_subquery()
    )
    rows = await session.execute(
        select(Tag, contacts).where(Tag.workspace_id == workspace.id).order_by(func.lower(Tag.name))
    )
    items = [
        ManagedTag(
            id=tag.id,
            name=tag.name,
            description=tag.description,
            color=tag.color,
            contact_count=count,
        )
        for tag, count in rows
    ]
    limit = await get_limit(session, workspace.id, "tags")
    return Tags(items=items, used=len(items), limit=limit, auto_tagging=workspace.auto_tagging)


async def _find(session: AsyncSession, workspace_id: UUID, tag_id: UUID) -> Tag:
    tag = await session.scalar(
        select(Tag).where(Tag.id == tag_id, Tag.workspace_id == workspace_id)
    )
    if tag is None:
        raise not_found()
    return tag


async def _save(session: AsyncSession, workspace: Workspace, tag: Tag) -> ManagedTag:
    session.add(tag)
    name = tag.name
    try:
        await session.commit()
    except IntegrityError as error:
        if "uq_tags_name" not in str(error):
            raise
        raise validation_error({"name": f"You already have a tag named '{name}'."}) from None
    _changed(workspace.id)
    tags = await list_tags(session, workspace)
    return next(item for item in tags.items if item.id == tag.id)


def _changed(workspace_id: UUID) -> None:
    """Every contact and chat on the open screens shows its tags."""
    publish(workspace_id, "tags.updated", {})


async def add_tag(session: AsyncSession, workspace: Workspace, new: NewTag) -> ManagedTag:
    await require_limit(session, workspace.id, "tags")
    return await _save(session, workspace, Tag(workspace_id=workspace.id, **new.model_dump()))


async def change_tag(
    session: AsyncSession, workspace: Workspace, tag_id: UUID, change: TagChange
) -> ManagedTag:
    tag = await _find(session, workspace.id, tag_id)
    for name, value in changes(change, *TagChange.model_fields).items():
        setattr(tag, name, value)
    return await _save(session, workspace, tag)


async def delete_tag(session: AsyncSession, workspace: Workspace, tag_id: UUID) -> None:
    await session.delete(await _find(session, workspace.id, tag_id))
    await session.commit()
    _changed(workspace.id)


async def switch_auto_tagging(
    session: AsyncSession, workspace: Workspace, on: bool
) -> TaggingSettings:
    workspace.auto_tagging = on
    await session.commit()
    _changed(workspace.id)
    return TaggingSettings(auto_tagging=on)


# The tags of one contact


async def tag_contact(
    session: AsyncSession, access: Access, contact_id: UUID, tag_id: UUID
) -> ContactOut:
    """By hand, so the AI may add it again too. A tag that is already there stays as it is."""
    contact = await find_contact(session, access, contact_id, lock=True)
    tag = await _find(session, access.workspace.id, tag_id)
    link = {"contact_id": contact.id, "tag_id": tag.id}
    await session.execute(
        insert(ContactTag)
        .values(**link, workspace_id=access.workspace.id, source="person", added_by=access.user.id)
        .on_conflict_do_nothing()
    )
    await session.execute(delete(ContactTagBlock).filter_by(**link))
    return await _show(session, access, contact)


async def untag_contact(
    session: AsyncSession, access: Access, contact_id: UUID, tag_id: UUID
) -> ContactOut:
    """People's corrections win: the AI doesn't add it to this contact again."""
    contact = await find_contact(session, access, contact_id, lock=True)
    tag = await _find(session, access.workspace.id, tag_id)
    link = {"contact_id": contact.id, "tag_id": tag.id}
    await session.execute(delete(ContactTag).filter_by(**link))
    await session.execute(
        insert(ContactTagBlock)
        .values(**link, workspace_id=access.workspace.id)
        .on_conflict_do_nothing()
    )
    return await _show(session, access, contact)


async def _show(session: AsyncSession, access: Access, contact: Contact) -> ContactOut:
    await session.commit()
    await contact_changed(session, contact.id)
    return await get_contact(session, access, contact.id)

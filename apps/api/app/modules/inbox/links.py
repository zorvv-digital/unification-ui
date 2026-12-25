"""What contacts and team need from the inbox. Only its tables, so nothing imports in a circle."""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy import ColumnElement, func, select, true, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.identity.access import Access
from app.modules.inbox.models import Conversation
from app.realtime.hub import publish


def may_see(access: Access) -> ColumnElement[bool]:
    """R1: without "See old chats" only chats that began after the person joined."""
    if access.can("chats.view_history"):
        return true()
    return Conversation.created_at >= access.membership.joined_at


def announce(conversation: Conversation, type: str, message_id: UUID | None = None) -> None:
    """Tells the open browsers. Call it after the commit."""
    data = {"conversation_id": str(conversation.id)}
    if message_id:
        data["message_id"] = str(message_id)
    publish(conversation.workspace_id, type, data, conversation.created_at)


async def conversations_of(
    session: AsyncSession, access: Access, contact_ids: Collection[UUID]
) -> dict[UUID, UUID]:
    """The newest chat of each contact, if the person may see it."""
    rows = await session.execute(
        select(Conversation.contact_id, Conversation.id)
        .where(
            Conversation.workspace_id == access.workspace.id,
            Conversation.contact_id.in_(contact_ids),
            may_see(access),
        )
        .order_by(Conversation.last_message_at)
    )
    return {contact_id: id for contact_id, id in rows}


async def contact_changed(session: AsyncSession, contact_id: UUID) -> None:
    """The chat list shows the contact too."""
    for conversation in await session.scalars(
        select(Conversation).where(Conversation.contact_id == contact_id)
    ):
        announce(conversation, "conversation.updated")


async def count_assigned(session: AsyncSession, workspace_id: UUID) -> dict[UUID, int]:
    rows = await session.execute(
        select(Conversation.assigned_to, func.count())
        .where(Conversation.workspace_id == workspace_id, Conversation.assigned_to.is_not(None))
        .group_by(Conversation.assigned_to)
    )
    return {member_id: count for member_id, count in rows}


async def unassign_all(session: AsyncSession, member_id: UUID) -> list[Conversation]:
    """Part of the caller's transaction; announce the chats after it."""
    rows = await session.scalars(
        update(Conversation)
        .where(Conversation.assigned_to == member_id)
        .values(assigned_to=None, assigned_at=None)
        .returning(Conversation)
    )
    return list(rows)

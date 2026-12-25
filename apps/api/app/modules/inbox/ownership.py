"""One person per chat, so two people don't answer the same customer."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError, validation_error
from app.modules.identity.access import Access, forbidden
from app.modules.identity.models import Membership, User
from app.modules.inbox.links import announce
from app.modules.inbox.models import Conversation
from app.modules.inbox.schemas import Conversation as ConversationOut
from app.modules.inbox.service import find_conversation, get_conversation


async def _give_to(
    session: AsyncSession, access: Access, conversation: Conversation, member_id: UUID | None
) -> ConversationOut:
    if conversation.assigned_to != member_id:
        conversation.assigned_to = member_id
        conversation.assigned_at = datetime.now(UTC) if member_id else None
    await session.commit()
    announce(conversation, "conversation.updated")
    return await get_conversation(session, access, conversation.id)


async def claim(session: AsyncSession, access: Access, conversation_id: UUID) -> ConversationOut:
    conversation = await find_conversation(session, access, conversation_id, lock=True)
    if conversation.assigned_to not in (None, access.membership.id):
        name = await session.scalar(
            select(User.name).join(Membership).where(Membership.id == conversation.assigned_to)
        )
        raise ApiError(409, "already_assigned", f"{name} just took this chat.")
    return await _give_to(session, access, conversation, access.membership.id)


async def assign(
    session: AsyncSession, access: Access, conversation_id: UUID, member_id: UUID
) -> ConversationOut:
    conversation = await find_conversation(session, access, conversation_id, lock=True)
    member = await session.scalar(
        select(Membership.id).where(
            Membership.id == member_id,
            Membership.workspace_id == access.workspace.id,
            Membership.status == "active",
        )
    )
    if member is None:
        raise validation_error({"member_id": "Choose someone from your team."})
    return await _give_to(session, access, conversation, member_id)


async def release(session: AsyncSession, access: Access, conversation_id: UUID) -> ConversationOut:
    conversation = await find_conversation(session, access, conversation_id, lock=True)
    if not access.is_owner and conversation.assigned_to != access.membership.id:
        raise forbidden("owner")
    return await _give_to(session, access, conversation, None)

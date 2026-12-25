from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import not_found
from app.core.schemas import changes
from app.modules.inbox.models import QuickReply
from app.modules.inbox.schemas import NewQuickReply, QuickReplies, QuickReplyChange
from app.modules.inbox.schemas import QuickReply as QuickReplyOut


def _out(quick_reply: QuickReply) -> QuickReplyOut:
    return QuickReplyOut.model_validate(quick_reply, from_attributes=True)


async def list_quick_replies(session: AsyncSession, workspace_id: UUID) -> QuickReplies:
    rows = await session.scalars(
        select(QuickReply)
        .where(QuickReply.workspace_id == workspace_id)
        .order_by(func.lower(QuickReply.title), QuickReply.id)
    )
    return QuickReplies(items=[_out(row) for row in rows])


async def _find(session: AsyncSession, workspace_id: UUID, quick_reply_id: UUID) -> QuickReply:
    quick_reply = await session.scalar(
        select(QuickReply).where(
            QuickReply.id == quick_reply_id, QuickReply.workspace_id == workspace_id
        )
    )
    if quick_reply is None:
        raise not_found()
    return quick_reply


async def add_quick_reply(
    session: AsyncSession, workspace_id: UUID, new: NewQuickReply
) -> QuickReplyOut:
    quick_reply = QuickReply(workspace_id=workspace_id, **new.model_dump())
    session.add(quick_reply)
    await session.commit()
    return _out(quick_reply)


async def change_quick_reply(
    session: AsyncSession, workspace_id: UUID, quick_reply_id: UUID, change: QuickReplyChange
) -> QuickReplyOut:
    quick_reply = await _find(session, workspace_id, quick_reply_id)
    for name, value in changes(change, "title", "body").items():
        setattr(quick_reply, name, value)
    await session.commit()
    return _out(quick_reply)


async def delete_quick_reply(
    session: AsyncSession, workspace_id: UUID, quick_reply_id: UUID
) -> None:
    await session.delete(await _find(session, workspace_id, quick_reply_id))
    await session.commit()

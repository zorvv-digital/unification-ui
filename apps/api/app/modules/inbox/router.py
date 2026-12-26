from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, UploadFile

from app.core.db import Session
from app.core.schemas import ERRORS, Channel, Page
from app.modules.identity.access import Access, Member, Owner, allowed_to
from app.modules.inbox import ownership, quick_replies, sending, service
from app.modules.inbox.schemas import (
    Conversation,
    Converted,
    Message,
    NewAssignee,
    NewMessage,
    NewNote,
    NewQuickReply,
    QuickReplies,
    QuickReply,
    QuickReplyChange,
    Upload,
)

router = APIRouter(prefix="/api/v1/workspaces/{wid}", tags=["inbox"], responses=ERRORS)

Replier = Annotated[Access, Depends(allowed_to("chats.reply"))]


@router.get("/conversations")
async def list_conversations(
    session: Session,
    member: Member,
    channel: Channel | None = None,
    assigned: Annotated[UUID | None, Query(description="Member id")] = None,
    unread: bool | None = None,
    waiting: Annotated[bool | None, Query(description="Waiting for our reply")] = None,
    handed_over: Annotated[bool | None, Query(description="The AI asked for a person")] = None,
    ai: Annotated[
        Literal["on", "off"] | None, Query(description="`ai.effective` of the chat")
    ] = None,
    tag_id: Annotated[UUID | None, Query(description="The contact has this tag")] = None,
    wa_closed: Annotated[bool | None, Query(description="WhatsApp, 24 hours passed")] = None,
    from_: Annotated[
        date | None, Query(alias="from", description="Day of the last message, business timezone")
    ] = None,
    to: Annotated[date | None, Query(description="Last day, included")] = None,
    q: Annotated[str | None, Query(description="Part of a name or a message")] = None,
    cursor: str | None = None,
) -> Page[Conversation]:
    """Newest message first, 50 per page. A filter that is left out or false is off."""
    return await service.list_conversations(
        session,
        member,
        channel=channel,
        assigned=assigned,
        unread=unread,
        waiting=waiting,
        handed_over=handed_over,
        ai=ai,
        tag_id=tag_id,
        wa_closed=wa_closed,
        from_=from_,
        to=to,
        q=q,
        cursor=cursor,
    )


@router.get("/conversations/{conversation_id}")
async def get_conversation(session: Session, member: Member, conversation_id: UUID) -> Conversation:
    return await service.get_conversation(session, member, conversation_id)


@router.get("/conversations/{conversation_id}/messages")
async def list_messages(
    session: Session,
    member: Member,
    conversation_id: UUID,
    before: Annotated[str | None, Query(description="`next_cursor` of the last answer")] = None,
) -> Page[Message]:
    """Newest first, 50 per page."""
    return await service.list_messages(session, member, conversation_id, before)


@router.post("/conversations/{conversation_id}/read", status_code=204)
async def mark_read(session: Session, member: Member, conversation_id: UUID) -> None:
    await service.mark_read(session, member, conversation_id)


@router.post("/conversations/{conversation_id}/messages", status_code=202)
async def send_message(
    session: Session, member: Replier, conversation_id: UUID, body: NewMessage
) -> Message:
    """Saved and queued; ticks and failures follow as live updates."""
    return await sending.reply(session, member, conversation_id, body)


@router.post("/messages/{message_id}/retry", status_code=202)
async def retry_message(session: Session, member: Replier, message_id: UUID) -> Message:
    """Only for `status: failed`."""
    return await sending.retry(session, member, message_id)


@router.post("/conversations/{conversation_id}/notes", status_code=201)
async def add_note(
    session: Session, member: Member, conversation_id: UUID, body: NewNote
) -> Message:
    """Only the team sees it; it is never sent to the customer."""
    return await sending.add_note(session, member, conversation_id, body.text)


@router.post("/conversations/{conversation_id}/typing", status_code=204)
async def typing(session: Session, member: Replier, conversation_id: UUID) -> None:
    """A person is typing."""
    await service.record_typing(session, member, conversation_id)


@router.post("/uploads", status_code=201)
async def upload(session: Session, member: Replier, file: UploadFile) -> Upload:
    """JPG, PNG up to 5 MB, PDF up to 25 MB. Send the `upload_id` with the message."""
    return await sending.upload(session, member, file)


@router.post("/conversations/{conversation_id}/waiting/done")
async def mark_done(session: Session, member: Replier, conversation_id: UUID) -> Conversation:
    """Hides the waiting badge until the customer writes again."""
    return await service.mark_done(session, member, conversation_id)


@router.put("/conversations/{conversation_id}/converted")
async def set_converted(
    session: Session, member: Replier, conversation_id: UUID, body: Converted
) -> Conversation:
    return await service.set_converted(session, member, conversation_id, body.converted)


@router.post("/conversations/{conversation_id}/claim")
async def claim(session: Session, member: Member, conversation_id: UUID) -> Conversation:
    """`409 already_assigned` when someone else was faster."""
    return await ownership.claim(session, member, conversation_id)


@router.put("/conversations/{conversation_id}/assignee")
async def assign(
    session: Session,
    member: Annotated[Access, Depends(allowed_to("chats.assign_others"))],
    conversation_id: UUID,
    body: NewAssignee,
) -> Conversation:
    return await ownership.assign(session, member, conversation_id, body.member_id)


@router.delete("/conversations/{conversation_id}/assignee")
async def release(session: Session, member: Member, conversation_id: UUID) -> Conversation:
    return await ownership.release(session, member, conversation_id)


@router.get("/quick-replies")
async def list_quick_replies(session: Session, member: Member) -> QuickReplies:
    return await quick_replies.list_quick_replies(session, member.workspace.id)


@router.post("/quick-replies", status_code=201)
async def add_quick_reply(session: Session, owner: Owner, body: NewQuickReply) -> QuickReply:
    return await quick_replies.add_quick_reply(session, owner.workspace.id, body)


@router.patch("/quick-replies/{quick_reply_id}")
async def change_quick_reply(
    session: Session, owner: Owner, quick_reply_id: UUID, body: QuickReplyChange
) -> QuickReply:
    return await quick_replies.change_quick_reply(session, owner.workspace.id, quick_reply_id, body)


@router.delete("/quick-replies/{quick_reply_id}", status_code=204)
async def delete_quick_reply(session: Session, owner: Owner, quick_reply_id: UUID) -> None:
    await quick_replies.delete_quick_reply(session, owner.workspace.id, quick_reply_id)

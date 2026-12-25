from datetime import UTC, date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, UploadFile

from app.core.schemas import ERRORS, Channel, Page
from app.modules.example_ids import example_id
from app.modules.inbox import examples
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


@router.get("/conversations")
async def list_conversations(
    wid: UUID,
    channel: Channel | None = None,
    assigned: Annotated[UUID | None, Query(description="Member id")] = None,
    unread: bool | None = None,
    waiting: Annotated[bool | None, Query(description="Waiting for our reply")] = None,
    wa_closed: Annotated[bool | None, Query(description="WhatsApp, 24 hours passed")] = None,
    from_: Annotated[
        date | None, Query(alias="from", description="Day of the last message, business timezone")
    ] = None,
    to: Annotated[date | None, Query(description="Last day, included")] = None,
    q: Annotated[str | None, Query(description="Part of a name or a message")] = None,
    cursor: str | None = None,
) -> Page[Conversation]:
    """Newest message first, 50 per page. A filter that is left out or false is off."""
    items = [c for c in examples.CONVERSATIONS if channel in (None, c.channel)]
    if unread:
        items = [c for c in items if c.unread]
    if waiting:
        items = [c for c in items if c.waiting_since]
    return Page(items=items, next_cursor=None)


@router.get("/conversations/{conversation_id}")
async def get_conversation(wid: UUID, conversation_id: UUID) -> Conversation:
    items = examples.CONVERSATIONS
    return next((c for c in items if c.id == conversation_id), items[0])


@router.get("/conversations/{conversation_id}/messages")
async def list_messages(
    wid: UUID,
    conversation_id: UUID,
    before: Annotated[str | None, Query(description="`next_cursor` of the last answer")] = None,
) -> Page[Message]:
    """Newest first, 50 per page."""
    return Page(items=examples.MESSAGES, next_cursor=None)


@router.post("/conversations/{conversation_id}/read", status_code=204)
async def mark_read(wid: UUID, conversation_id: UUID) -> None: ...


@router.post("/conversations/{conversation_id}/messages", status_code=202)
async def send_message(wid: UUID, conversation_id: UUID, body: NewMessage) -> Message:
    """Saved and queued; ticks and failures follow as live updates."""
    return examples.MESSAGES[4].model_copy(
        update={
            "id": example_id(7, 99),
            "type": body.type,
            "text": body.text,
            "reply_to": None,
            "status": "queued",
            "client_id": body.client_id,
            "sent_at": datetime.now(UTC),
        }
    )


@router.post("/messages/{message_id}/retry", status_code=202)
async def retry_message(wid: UUID, message_id: UUID) -> Message:
    """Only for `status: failed`."""
    return examples.MESSAGES[2].model_copy(update={"status": "queued", "error": None})


@router.post("/conversations/{conversation_id}/notes", status_code=201)
async def add_note(wid: UUID, conversation_id: UUID, body: NewNote) -> Message:
    """Only the team sees it; it is never sent to the customer."""
    return examples.MESSAGES[3].model_copy(
        update={"id": example_id(7, 98), "text": body.text, "sent_at": datetime.now(UTC)}
    )


@router.post("/conversations/{conversation_id}/typing", status_code=204)
async def typing(wid: UUID, conversation_id: UUID) -> None:
    """A person is typing."""


@router.post("/uploads", status_code=201)
async def upload(wid: UUID, file: UploadFile) -> Upload:
    """JPG, PNG up to 5 MB, PDF up to 25 MB. Send the `upload_id` with the message."""
    return Upload(
        upload_id=example_id(11, 1),
        name=file.filename or "file",
        mime=file.content_type or "application/pdf",
        size_bytes=file.size or 0,
    )


@router.post("/conversations/{conversation_id}/waiting/done")
async def mark_done(wid: UUID, conversation_id: UUID) -> Conversation:
    """Hides the waiting badge until the customer writes again."""
    chat = await get_conversation(wid, conversation_id)
    return chat.model_copy(update={"waiting_since": None})


@router.put("/conversations/{conversation_id}/converted")
async def set_converted(wid: UUID, conversation_id: UUID, body: Converted) -> Conversation:
    chat = await get_conversation(wid, conversation_id)
    return chat.model_copy(update={"converted": body.converted})


@router.post("/conversations/{conversation_id}/claim")
async def claim(wid: UUID, conversation_id: UUID) -> Conversation:
    """`409 already_assigned` when someone else was faster."""
    chat = await get_conversation(wid, conversation_id)
    return chat.model_copy(update={"assigned_to": examples.ASSIGNEE})


@router.put("/conversations/{conversation_id}/assignee")
async def assign(wid: UUID, conversation_id: UUID, body: NewAssignee) -> Conversation:
    chat = await get_conversation(wid, conversation_id)
    return chat.model_copy(update={"assigned_to": examples.ASSIGNEE})


@router.delete("/conversations/{conversation_id}/assignee")
async def release(wid: UUID, conversation_id: UUID) -> Conversation:
    chat = await get_conversation(wid, conversation_id)
    return chat.model_copy(update={"assigned_to": None})


@router.get("/quick-replies")
async def list_quick_replies(wid: UUID) -> QuickReplies:
    return QuickReplies(items=examples.QUICK_REPLIES)


@router.post("/quick-replies", status_code=201)
async def add_quick_reply(wid: UUID, body: NewQuickReply) -> QuickReply:
    return QuickReply(id=example_id(8, 3), **body.model_dump())


@router.patch("/quick-replies/{quick_reply_id}")
async def change_quick_reply(wid: UUID, quick_reply_id: UUID, body: QuickReplyChange) -> QuickReply:
    return examples.QUICK_REPLIES[0].model_copy(update=body.model_dump(exclude_unset=True))


@router.delete("/quick-replies/{quick_reply_id}", status_code=204)
async def delete_quick_reply(wid: UUID, quick_reply_id: UUID) -> None: ...

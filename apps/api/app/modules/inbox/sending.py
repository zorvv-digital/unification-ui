from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError, not_found, validation_error
from app.core.files import check_upload, stored
from app.jobs.app import enqueue
from app.modules.channels.models import ChannelAccount
from app.modules.contacts.models import Contact
from app.modules.contacts.service import shown_name, touch
from app.modules.identity.access import Access
from app.modules.inbox.incoming import show_as_newest
from app.modules.inbox.links import announce, may_see
from app.modules.inbox.models import Attachment, Conversation, Message
from app.modules.inbox.reply_window import may_send, reply_state
from app.modules.inbox.schemas import Message as MessageOut
from app.modules.inbox.schemas import NewMessage, Upload
from app.modules.inbox.service import CHANNEL_NAMES, find_conversation, messages_out

_WINDOW_CLOSED = {
    "person_only": "24 hours passed. Only a person can reply now.",
    "template_only": "24 hours passed. WhatsApp allows only an approved template now.",
    "closed": "7 days passed. You can reply when {name} messages again.",
}


async def upload(session: AsyncSession, access: Access, file: UploadFile) -> Upload:
    checked = await check_upload(file)
    async with stored(access.workspace.id, checked.data, checked.mime) as key:
        attachment = Attachment(
            workspace_id=access.workspace.id,
            uploaded_by=access.user.id,
            mime=checked.mime,
            size_bytes=len(checked.data),
            filename=checked.filename,
            storage_key=key,
            status="stored",
        )
        session.add(attachment)
        await session.commit()
    return Upload(
        upload_id=attachment.id,
        name=attachment.filename,
        mime=attachment.mime,
        size_bytes=attachment.size_bytes,
    )


async def check_may_send(
    session: AsyncSession, conversation: Conversation, sender_type: str, access: Access | None
) -> None:
    """Refuses at once what the job would refuse later."""
    account = await session.get_one(ChannelAccount, conversation.channel_account_id)
    if account.status != "connected":
        raise ApiError(
            409,
            "channel_disconnected",
            f"{CHANNEL_NAMES[account.type]} is disconnected. Reconnect it in Channels.",
        )
    state, _ = reply_state(conversation.channel, conversation.last_inbound_at, datetime.now(UTC))
    if not may_send(state, sender_type):
        contact = await session.get_one(Contact, conversation.contact_id)
        name = shown_name(contact, access) if access else "the customer"
        raise ApiError(409, "window_closed", _WINDOW_CLOSED[state].format(name=name))


async def _take_upload(
    session: AsyncSession, conversation: Conversation, new: NewMessage, access: Access | None
) -> Attachment:
    query = select(Attachment).where(
        Attachment.id == new.upload_id,
        Attachment.workspace_id == conversation.workspace_id,
        Attachment.message_id.is_(None),
    )
    if access:
        query = query.where(Attachment.uploaded_by == access.user.id)
    attachment = await session.scalar(query.with_for_update())
    is_image = attachment is not None and attachment.mime.startswith("image/")
    if attachment is None or is_image != (new.type == "image"):
        raise validation_error({"upload_id": "Upload the file again."})
    return attachment


async def _check_quote(
    session: AsyncSession, conversation: Conversation, reply_to_id: UUID | None
) -> None:
    if reply_to_id is None:
        return
    quote = await session.get(Message, reply_to_id)
    if (
        quote is None
        or quote.conversation_id != conversation.id
        or quote.direction == "note"  # the customer must never see it
    ):
        raise validation_error({"reply_to_id": "This message can't be quoted."})


SenderType = Literal["person", "ai", "campaign", "system"]


async def lock_chat(session: AsyncSession, conversation: Conversation) -> None:
    """Loads it again and holds it. The contact first, like an incoming message does: two that wait
    for each other would both fail."""
    await session.execute(
        select(Contact.id).where(Contact.id == conversation.contact_id).with_for_update()
    )
    await session.refresh(conversation, with_for_update=True)


async def send(
    session: AsyncSession,
    conversation: Conversation,
    new: NewMessage,
    sender_type: SenderType,
    access: Access | None = None,
) -> Message:
    """Saves and queues a message. `access` = the person who writes it."""
    # Locked: a double click waits here and then finds the first message.
    await lock_chat(session, conversation)
    first = await session.scalar(
        select(Message).where(
            Message.conversation_id == conversation.id, Message.client_id == new.client_id
        )
    )
    if first:
        await session.commit()  # only gives the lock back
        return first
    await check_may_send(session, conversation, sender_type, access)
    message = await _save(session, conversation, new, sender_type, access)
    await session.commit()
    _announce_new(conversation, [message])
    return message


@dataclass(frozen=True)
class NewFile:
    """A file that is in the storage already, only for this chat."""

    storage_key: str
    mime: str
    size_bytes: int
    filename: str


async def send_all(
    session: AsyncSession,
    conversation: Conversation,
    messages: Sequence[NewMessage],
    sender_type: SenderType,
    *,
    files: Sequence[NewFile] = (),
) -> None:
    """For the AI: texts and then files, all of them or none, together with what else the caller
    changed. Commits."""
    await lock_chat(session, conversation)
    await check_may_send(session, conversation, sender_type, None)
    saved = [await _save(session, conversation, new, sender_type, None) for new in messages]
    for number, file in enumerate(files):
        upload = Attachment(
            workspace_id=conversation.workspace_id,
            mime=file.mime,
            size_bytes=file.size_bytes,
            filename=file.filename,
            storage_key=file.storage_key,
            status="stored",
        )
        session.add(upload)
        await session.flush()
        new = NewMessage(
            type="image" if file.mime.startswith("image/") else "document",
            upload_id=upload.id,
            client_id=f"{messages[0].client_id}:file:{number}",
        )
        saved.append(await _save(session, conversation, new, sender_type, None))
    await session.commit()
    _announce_new(conversation, saved)


def _announce_new(conversation: Conversation, messages: Sequence[Message]) -> None:
    for message in messages:
        announce(conversation, "message.created", message.id)
    announce(conversation, "conversation.updated")


async def _save(
    session: AsyncSession,
    conversation: Conversation,
    new: NewMessage,
    sender_type: SenderType,
    access: Access | None,
) -> Message:
    """Part of the caller's transaction, which has locked the chat."""
    await _check_quote(session, conversation, new.reply_to_id)
    if new.type == "text" and not new.text:
        raise validation_error({"text": "Write a message."})
    file = None
    if new.type != "text":
        file = await _take_upload(session, conversation, new, access)

    now = datetime.now(UTC)
    is_answer = sender_type in ("person", "ai")
    waiting = conversation.waiting_since if is_answer else None
    message = Message(
        workspace_id=conversation.workspace_id,
        conversation_id=conversation.id,
        channel_account_id=conversation.channel_account_id,
        direction="out",
        sender_type=sender_type,
        sender_id=access.membership.id if access else None,
        type=new.type,
        text=new.text,
        payload={"waited_since": waiting.isoformat()} if waiting else {},
        reply_to_id=new.reply_to_id,
        status="queued",
        client_id=new.client_id,
        sent_at=now,
    )
    session.add(message)
    await session.flush()
    if file:
        file.message_id = message.id
    show_as_newest(conversation, message)
    if is_answer:
        conversation.waiting_since = conversation.ai_failed_at = None
    if access and conversation.assigned_to is None:
        # V3: who answers takes the chat.
        conversation.assigned_to, conversation.assigned_at = access.membership.id, now
    touch(await session.get_one(Contact, conversation.contact_id), now)
    await _queue(session, message)
    return message


async def _queue(session: AsyncSession, message: Message) -> None:
    """The messages of one chat leave one after the other."""
    await enqueue(
        session,
        "inbox.send_message",
        in_line=f"chat:{message.conversation_id}",
        message_id=str(message.id),
    )


async def reply(
    session: AsyncSession, access: Access, conversation_id: UUID, new: NewMessage
) -> MessageOut:
    conversation = await find_conversation(session, access, conversation_id)
    message = await send(session, conversation, new, "person", access)
    return (await messages_out(session, conversation.channel, [message]))[0]


async def retry(session: AsyncSession, access: Access, message_id: UUID) -> MessageOut:
    row = (
        await session.execute(
            select(Message, Conversation)
            .join(Conversation)
            .where(
                Message.id == message_id,
                Message.workspace_id == access.workspace.id,
                may_see(access),
            )
            .with_for_update()
        )
    ).one_or_none()
    if row is None:
        raise not_found()
    message, conversation = row
    if message.status != "failed":
        raise ApiError(409, "not_failed", "This message is already on its way.")
    await check_may_send(session, conversation, message.sender_type, access)
    message.status, message.error_code = "queued", None
    message.sent_at = datetime.now(UTC)
    show_as_newest(conversation, message)
    if conversation.waiting_since:
        message.payload = {
            **message.payload,
            "waited_since": conversation.waiting_since.isoformat(),
        }
        conversation.waiting_since = None
    await _queue(session, message)
    await session.commit()
    announce(conversation, "message.updated", message.id)
    announce(conversation, "conversation.updated")
    return (await messages_out(session, conversation.channel, [message]))[0]


async def add_note(
    session: AsyncSession, access: Access, conversation_id: UUID, text: str
) -> MessageOut:
    """Only for the team: it has no job, so nothing can send it."""
    conversation = await find_conversation(session, access, conversation_id, lock=True)
    note = Message(
        workspace_id=conversation.workspace_id,
        conversation_id=conversation.id,
        channel_account_id=conversation.channel_account_id,
        direction="note",
        sender_type="person",
        sender_id=access.membership.id,
        type="text",
        text=text,
        payload={},
        status="received",
        sent_at=datetime.now(UTC),
    )
    session.add(note)
    show_as_newest(conversation, note)
    await session.commit()
    announce(conversation, "message.created", note.id)
    announce(conversation, "conversation.updated")
    return (await messages_out(session, conversation.channel, [note]))[0]

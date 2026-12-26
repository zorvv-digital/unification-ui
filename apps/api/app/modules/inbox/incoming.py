"""What the platforms deliver: messages, ticks, deletions."""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import exists, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_storage
from app.jobs.app import enqueue
from app.modules.ai.arrival import on_customer_message
from app.modules.channels.models import ChannelAccount
from app.modules.contacts.models import Contact
from app.modules.contacts.service import on_customer_text, resolve_contact
from app.modules.inbox.links import announce
from app.modules.inbox.models import Attachment, Conversation, Message
from app.modules.inbox.service import preview
from app.modules.tagging.classifier import classify_later
from app.ports.channel import InboundMessage, MessageDeleted, SendResult, StatusUpdate

# Ticks only go forward: "read" may arrive before "delivered".
_BEFORE = {
    "sent": ["queued"],
    "delivered": ["queued", "sent"],
    "read": ["queued", "sent", "delivered"],
    "failed": ["queued", "sent"],
}


async def _find_message(
    session: AsyncSession, account: ChannelAccount, external_id: str | None
) -> Message | None:
    if external_id is None:
        return None
    return await session.scalar(
        select(Message).where(
            Message.channel_account_id == account.id, Message.external_id == external_id
        )
    )


async def _get_conversation(
    session: AsyncSession, account: ChannelAccount, contact: Contact, at: datetime
) -> Conversation:
    """Found or made, and locked."""
    await session.execute(
        insert(Conversation)
        .values(
            workspace_id=account.workspace_id,
            channel_account_id=account.id,
            contact_id=contact.id,
            channel=account.type,
            last_message_at=at,
            created_at=min(at, datetime.now(UTC)),
        )
        .on_conflict_do_nothing()
    )
    return await session.scalar(
        select(Conversation)
        .where(Conversation.channel_account_id == account.id, Conversation.contact_id == contact.id)
        .with_for_update()
    )


def show_as_newest(conversation: Conversation, message: Message) -> None:
    if message.sent_at >= conversation.last_message_at:
        conversation.last_message_at = message.sent_at
        conversation.last_message_preview = (preview(message) or "New message")[:120]
        conversation.last_message_direction = message.direction


async def _customer_wrote(session: AsyncSession, conversation: Conversation, at: datetime) -> None:
    conversation.last_inbound_at = max(conversation.last_inbound_at or at, at)
    answered = exists().where(
        Message.conversation_id == conversation.id,
        Message.direction == "out",
        Message.sender_type.not_in(["campaign", "system"]),
        Message.status != "failed",
        Message.sent_at > at,
    )
    if not await session.scalar(select(answered)):
        conversation.waiting_since = min(conversation.waiting_since or at, at)


def _payload(inbound: InboundMessage) -> dict:
    payload = {
        "location": inbound.location and inbound.location.model_dump(),
        "history": inbound.is_history,
        "media_follows": inbound.media_follows,
    }
    return {name: value for name, value in payload.items() if value}


async def _add_file(session: AsyncSession, message: Message, inbound: InboundMessage) -> None:
    """In the history it arrives after its message."""
    message.type, message.text = inbound.type, inbound.text
    kept = {name: value for name, value in message.payload.items() if name != "media_follows"}
    message.payload = kept | {"media_ref": inbound.media.ref}
    attachment = Attachment(
        workspace_id=message.workspace_id,
        message_id=message.id,
        mime=inbound.media.mime,
        filename=inbound.media.filename,
    )
    session.add(attachment)
    await session.flush()
    # T2: at once, because Meta's links expire.
    await enqueue(session, "inbox.download_media", attachment_id=str(attachment.id))


async def _is_second_part(
    session: AsyncSession, conversation: Conversation, external_id: str
) -> bool:
    """The text of a file that we sent: it left as its own message, and we show them as one."""
    return bool(
        await session.scalar(
            select(Message.id).where(
                Message.conversation_id == conversation.id,
                Message.payload["other_ids"].has_key(external_id),
            )
        )
    )


async def ingest(session: AsyncSession, account: ChannelAccount, inbound: InboundMessage) -> None:
    """Saves one message, once. A blocked business gets it too: nothing is lost."""
    at = inbound.sent_at
    from_customer = not inbound.from_phone_app
    # It locks the contact, so the same message delivered twice at once waits here.
    contact = await resolve_contact(
        session, account, inbound.customer, at, from_customer=from_customer
    )
    known = await _find_message(session, account, inbound.external_id)
    if known:
        if inbound.media and known.payload.get("media_follows"):
            await _add_file(session, known, inbound)
            await session.commit()
        else:
            await session.rollback()
        return
    conversation = await _get_conversation(session, account, contact, at)
    if inbound.from_phone_app and await _is_second_part(session, conversation, inbound.external_id):
        await session.rollback()
        return
    conversation.created_at = min(conversation.created_at, at)  # the history comes newest first
    quote = await _find_message(session, account, inbound.reply_to_external_id)
    message = Message(
        workspace_id=account.workspace_id,
        conversation_id=conversation.id,
        channel_account_id=account.id,
        direction="in" if from_customer else "out",
        sender_type="customer" if from_customer else "phone_app",
        type=inbound.type,
        text=inbound.text,
        payload=_payload(inbound),
        external_id=inbound.external_id,
        reply_to_id=quote.id if quote else None,
        status="received" if from_customer else inbound.status,
        error_code="channel_error" if not from_customer and inbound.status == "failed" else None,
        sent_at=at,
    )
    session.add(message)
    await session.flush()
    if inbound.media:
        await _add_file(session, message, inbound)
    show_as_newest(conversation, message)
    if inbound.is_history:
        if from_customer:
            conversation.last_inbound_at = max(conversation.last_inbound_at or at, at)
        await session.commit()
        return  # thousands at once: the web app loads them again when the import moves on
    if from_customer:
        await _customer_wrote(session, conversation, at)
        if inbound.type == "text":
            await on_customer_text(session, contact, inbound.text or "")
        await on_customer_message(session, conversation, message)
        await classify_later(session, conversation, message)
    else:  # a person answered on the phone
        conversation.ai_failed_at = None
        if conversation.waiting_since and at >= conversation.waiting_since:
            conversation.waiting_since = None
    await session.commit()
    announce(conversation, "message.created", message.id)
    announce(conversation, "conversation.updated")


async def _announce_message(session: AsyncSession, message: Message) -> None:
    conversation = await session.get_one(Conversation, message.conversation_id)
    announce(conversation, "message.updated", message.id)
    announce(conversation, "conversation.updated")


async def _messages_of(
    session: AsyncSession, account: ChannelAccount, update: StatusUpdate
) -> Sequence[Message]:
    if update.up_to is None:
        message = await _find_message(session, account, update.external_id)
        return [message] if message else []
    return (
        await session.scalars(
            select(Message)
            .join(Conversation)
            .join(Contact)
            .where(
                Conversation.channel_account_id == account.id,
                Contact.external_id == update.customer_external_id,
                Message.direction == "out",
                Message.external_id.is_not(None),
                Message.sent_at <= update.up_to,
                Message.status.in_(_BEFORE[update.status]),
            )
        )
    ).all()


async def apply_status(
    session: AsyncSession, account: ChannelAccount, update: StatusUpdate
) -> None:
    changed = []
    for message in await _messages_of(session, account, update):
        if message.direction != "out" or message.status not in _BEFORE[update.status]:
            continue
        message.status = update.status
        if update.status == "failed":
            message.error_code = update.error_code or "channel_error"
            restore_waiting(await session.get_one(Conversation, message.conversation_id), message)
        changed.append(message)
    await session.commit()
    for message in changed:
        await _announce_message(session, message)


async def sent_as(session: AsyncSession, message: Message, contact: Contact, sent: SendResult):
    """Our message left. Its echo may have been faster: then it isn't one from the phone."""
    await session.refresh(contact, with_for_update=True)  # `ingest` waits for this lock
    echoes = await session.scalars(
        select(Message).where(
            Message.channel_account_id == message.channel_account_id,
            Message.external_id.in_([sent.external_message_id, *sent.other_ids]),
            Message.id != message.id,
        )
    )
    for echo in echoes:
        await session.delete(echo)
    await session.flush()
    message.external_id = sent.external_message_id
    if sent.other_ids:
        message.payload = {**message.payload, "other_ids": list(sent.other_ids)}
    message.status, message.error_code = "sent", None
    await session.commit()


def restore_waiting(conversation: Conversation, message: Message) -> None:
    """A reply that didn't arrive is no reply: the customer still waits."""
    waited_since = message.payload.get("waited_since")
    if waited_since and conversation.waiting_since is None:
        conversation.waiting_since = datetime.fromisoformat(waited_since)


async def delete_message(
    session: AsyncSession, account: ChannelAccount, deleted: MessageDeleted
) -> None:
    """The customer took it back: we don't keep the content."""
    message = await _find_message(session, account, deleted.external_id)
    if message is None:
        return
    file = await session.scalar(select(Attachment).where(Attachment.message_id == message.id))
    if file:
        await session.delete(file)
    message.type, message.text, message.payload = "unsupported", None, {"deleted": True}
    conversation = await session.get_one(Conversation, message.conversation_id)
    if message.sent_at == conversation.last_message_at:
        conversation.last_message_preview = "Message deleted"
    await session.commit()
    if file and file.storage_key:
        await get_storage().delete(file.storage_key)
    await _announce_message(session, message)


async def find_account(session: AsyncSession, type: str, external_id: str) -> ChannelAccount | None:
    """The only way from a platform's event to a business."""
    return await session.scalar(
        select(ChannelAccount).where(
            ChannelAccount.type == type,
            ChannelAccount.external_id == external_id,
            ChannelAccount.status != "disconnected",
        )
    )


async def get_attachment(session: AsyncSession, attachment_id: UUID) -> tuple | None:
    """(attachment, message, account), or `None` when the message was deleted meanwhile."""
    return (
        await session.execute(
            select(Attachment, Message, ChannelAccount)
            .join(Message, Attachment.message_id == Message.id)
            .join(ChannelAccount, Message.channel_account_id == ChannelAccount.id)
            .where(Attachment.id == attachment_id)
        )
    ).one_or_none()

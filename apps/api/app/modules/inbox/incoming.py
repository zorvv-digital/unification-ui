"""What the platforms deliver: messages, ticks, deletions."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import exists, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_storage
from app.jobs.app import enqueue
from app.modules.channels.models import ChannelAccount
from app.modules.contacts.models import Contact
from app.modules.contacts.service import on_customer_text, resolve_contact
from app.modules.inbox.links import announce
from app.modules.inbox.models import Attachment, Conversation, Message
from app.modules.inbox.service import preview
from app.ports.channel import InboundMessage, MessageDeleted, StatusUpdate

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
        Message.sender_type != "campaign",
        Message.status != "failed",
        Message.sent_at > at,
    )
    if not await session.scalar(select(answered)):
        conversation.waiting_since = min(conversation.waiting_since or at, at)


async def ingest(session: AsyncSession, account: ChannelAccount, inbound: InboundMessage) -> None:
    """Saves one message, once. A blocked business gets it too: nothing is lost."""
    at = inbound.sent_at
    from_customer = not inbound.from_phone_app
    # It locks the contact, so the same message delivered twice at once waits here.
    contact = await resolve_contact(
        session, account, inbound.customer, at, from_customer=from_customer
    )
    if await _find_message(session, account, inbound.external_id):
        await session.rollback()
        return
    conversation = await _get_conversation(session, account, contact, at)
    quote = await _find_message(session, account, inbound.reply_to_external_id)
    message = Message(
        workspace_id=account.workspace_id,
        conversation_id=conversation.id,
        channel_account_id=account.id,
        direction="in" if from_customer else "out",
        sender_type="customer" if from_customer else "phone_app",
        type=inbound.type,
        text=inbound.text,
        payload={"location": inbound.location.model_dump()} if inbound.location else {},
        external_id=inbound.external_id,
        reply_to_id=quote.id if quote else None,
        status="received" if from_customer else "sent",
        sent_at=at,
    )
    session.add(message)
    await session.flush()
    if inbound.media:
        message.payload = {"media_ref": inbound.media.ref}
        attachment = Attachment(
            workspace_id=account.workspace_id,
            message_id=message.id,
            mime=inbound.media.mime,
            filename=inbound.media.filename,
        )
        session.add(attachment)
        await session.flush()
        # T2: at once, because Meta's links expire.
        await enqueue(session, "inbox.download_media", attachment_id=str(attachment.id))
    show_as_newest(conversation, message)
    if from_customer:
        await _customer_wrote(session, conversation, at)
        if inbound.type == "text":
            await on_customer_text(session, contact, inbound.text or "")
    elif conversation.waiting_since and at >= conversation.waiting_since:
        conversation.waiting_since = None  # a person answered on the phone
    await session.commit()
    announce(conversation, "message.created", message.id)
    announce(conversation, "conversation.updated")


async def _announce_message(session: AsyncSession, message: Message) -> None:
    conversation = await session.get_one(Conversation, message.conversation_id)
    announce(conversation, "message.updated", message.id)
    announce(conversation, "conversation.updated")


async def apply_status(
    session: AsyncSession, account: ChannelAccount, update: StatusUpdate
) -> None:
    message = await _find_message(session, account, update.external_id)
    if message is None or message.status not in _BEFORE[update.status]:
        return
    message.status = update.status
    if update.status == "failed":
        message.error_code = update.error_code or "channel_error"
        restore_waiting(await session.get_one(Conversation, message.conversation_id), message)
    await session.commit()
    await _announce_message(session, message)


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

import logging
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_channel, get_storage
from app.core.db import get_sessionmaker
from app.core.files import stored
from app.jobs.app import GiveUp, job
from app.modules.channels.connection import (
    account_changed,
    connection_lost,
    history_moved,
    port_account,
    send_to,
)
from app.modules.channels.models import ChannelAccount, WebhookEvent
from app.modules.contacts.models import Contact
from app.modules.contacts.service import is_nameless, save_from_phonebook
from app.modules.identity.models import Workspace
from app.modules.inbox.incoming import (
    apply_status,
    delete_message,
    find_account,
    get_attachment,
    ingest,
    restore_waiting,
    sent_as,
)
from app.modules.inbox.links import announce
from app.modules.inbox.models import Attachment, Conversation, Message
from app.modules.inbox.reply_window import may_send, reply_state
from app.ports.channel import (
    ChannelError,
    ChannelUnavailable,
    InboundEvent,
    InboundMessage,
    OutboundFile,
    OutboundMessage,
    PhonebookEntry,
    RateLimited,
    Recipient,
    TokenInvalid,
)

log = logging.getLogger(__name__)


@job("inbox.process_event", queue="fast")
async def process_event(event_id: str) -> None:
    """One stored webhook. Running it again is safe: every message is saved once."""
    async with get_sessionmaker()() as session:
        event = await session.get_one(WebhookEvent, UUID(event_id))
        event.attempts += 1
        await session.commit()
        problem: Exception | None = None
        try:
            unused = await _read(session, get_channel().read_event(event.payload))
        except Exception as exc:
            problem = exc
            await session.rollback()
        event = await session.get_one(WebhookEvent, UUID(event_id))
        if problem:
            # Kept for `replay`. Only the kind of problem: its text may quote a customer.
            event.error = type(problem).__name__
        else:
            event.processed_at, event.error = datetime.now(UTC), unused
        await session.commit()
    if problem:
        raise problem


async def _read(session: AsyncSession, inbound: InboundEvent) -> str | None:
    """Hands every part to who needs it. One bad part doesn't hold up the others."""
    steps = [(_ingest, item) for item in inbound.messages]
    steps += [(apply_status, item) for item in inbound.statuses]
    steps += [(delete_message, item) for item in inbound.deleted]
    steps += [(_save_from_phonebook, item) for item in inbound.phonebook]
    steps += [(history_moved, item) for item in inbound.history]
    unused = "unhandled_field" if inbound.unhandled else None
    problem: Exception | None = None
    for step, item in steps:
        try:
            type = getattr(item, "account_type", "whatsapp")
            account = await find_account(session, type, item.account_external_id)
            if account:
                await step(session, account, item)
            else:
                unused = "unknown_account"
        except Exception as exc:
            log.exception("A part of a webhook failed")
            problem = problem or exc
            await session.rollback()
    for change in inbound.accounts:
        if not await account_changed(session, change):
            unused = "unknown_account"
    if problem:
        raise problem
    return unused


async def _ingest(session: AsyncSession, account: ChannelAccount, inbound: InboundMessage) -> None:
    if account.type != "whatsapp" and await is_nameless(session, account, inbound.customer):
        inbound.customer = await _with_name(account, inbound.customer)
    await ingest(session, account, inbound)


async def _with_name(account: ChannelAccount, customer: Recipient) -> Recipient:
    try:
        found = await get_channel().get_profile(port_account(account), customer.external_id)
    except ChannelError as error:
        # The message matters more. The next one asks again.
        log.warning("No name for a customer of channel %s: %s", account.id, error)
        found = None
    return found or customer


async def _save_from_phonebook(
    session: AsyncSession, account: ChannelAccount, entry: PhonebookEntry
) -> None:
    await save_from_phonebook(session, account, entry.customer)


async def download_failed(attachment_id: str) -> None:
    async with get_sessionmaker()() as session:
        attachment = await session.get(Attachment, UUID(attachment_id))
        if attachment is None:
            return
        attachment.status = "failed"
        await session.commit()
        message = await session.get_one(Message, attachment.message_id)
        conversation = await session.get_one(Conversation, message.conversation_id)
        announce(conversation, "message.updated", message.id)


@job("inbox.download_media", queue="fast", on_failed=download_failed)
async def download_media(attachment_id: str) -> None:
    async with get_sessionmaker()() as session:
        found = await get_attachment(session, UUID(attachment_id))
        if found is None or found[0].status == "stored":
            return
        attachment, message, account = found
        try:
            data, mime = await get_channel().get_media(
                port_account(account), message.payload["media_ref"]
            )
        except TokenInvalid as error:
            await connection_lost(session, account, error.code)
            raise GiveUp from error
        async with stored(attachment.workspace_id, data, mime) as key:
            attachment.storage_key, attachment.status = key, "stored"
            attachment.mime, attachment.size_bytes = mime, len(data)
            await session.commit()
        conversation = await session.get_one(Conversation, message.conversation_id)
        announce(conversation, "message.updated", message.id)


async def send_failed(message_id: str) -> None:
    """After the last try, or when a crash cut the send off: then nobody knows if it arrived."""
    async with get_sessionmaker()() as session:
        message = await session.get_one(Message, UUID(message_id))
        if message.status == "queued":
            await _fail(session, message, message.error_code or "unknown")


async def _fail(session: AsyncSession, message: Message, code: str) -> None:
    conversation = await session.get_one(Conversation, message.conversation_id)
    message.status, message.error_code = "failed", code
    restore_waiting(conversation, message)
    await session.commit()
    announce(conversation, "message.updated", message.id)
    announce(conversation, "conversation.updated")


@job("inbox.send_message", queue="fast", on_failed=send_failed, repeat_if_cut_off=False)
async def send_message(message_id: str) -> None:
    async with get_sessionmaker()() as session:
        message = await session.get_one(Message, UUID(message_id))
        if message.direction != "out" or message.status != "queued":
            return
        conversation = await session.get_one(Conversation, message.conversation_id)
        account = await session.get_one(ChannelAccount, message.channel_account_id)
        # Checked again: the window may have closed while it was waiting here.
        state, _ = reply_state(
            conversation.channel, conversation.last_inbound_at, datetime.now(UTC)
        )
        if account.status != "connected":
            return await _fail(session, message, "channel_disconnected")
        workspace = await session.get_one(Workspace, message.workspace_id)
        if workspace.status == "blocked" and message.sender_type != "person":
            return await _fail(session, message, "workspace_blocked")
        if not may_send(state, message.sender_type):
            return await _fail(session, message, "window_closed")

        message.human_agent = state == "person_only"
        outbound = await _outbound(session, message)
        contact = await session.get_one(Contact, conversation.contact_id)
        try:
            result = await send_to(account, contact, outbound)
        except (RateLimited, ChannelUnavailable) as error:
            message.error_code = error.code  # shown if the last try fails too
            await session.commit()
            raise
        except TokenInvalid as error:
            await _fail(session, message, error.code)
            return await connection_lost(session, account, error.code)
        except ChannelError as error:
            return await _fail(session, message, error.code)
        except Exception:
            # It may have arrived, so it is never sent again by itself.
            return await _fail(session, message, "unknown")
        await sent_as(session, message, contact, result)
        announce(conversation, "message.updated", message.id)


async def _outbound(session: AsyncSession, message: Message) -> OutboundMessage:
    quote = await session.get(Message, message.reply_to_id) if message.reply_to_id else None
    file = await session.scalar(select(Attachment).where(Attachment.message_id == message.id))
    storage = get_storage()
    return OutboundMessage(
        type=message.type,
        text=message.text,
        file=OutboundFile(
            data=await storage.read(file.storage_key),
            mime=file.mime,
            filename=file.filename,
            url=storage.url(file.storage_key),
        )
        if file
        else None,
        reply_to_external_id=quote.external_id if quote else None,
        human_agent=message.human_agent,
    )

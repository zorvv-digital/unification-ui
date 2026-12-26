"""One connected account: its keys, sending with it, and losing or getting back the connection."""

import logging
import re
from datetime import UTC, datetime

from sqlalchemy import Text, cast, delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_channel, get_connector
from app.core.secrets import decrypt
from app.modules.channels.models import ChannelAccount, WebhookEvent
from app.modules.contacts.models import Contact
from app.modules.notifications.service import notify
from app.ports.channel import (
    Account,
    AccountChange,
    ChannelUnavailable,
    HistoryProgress,
    OutboundMessage,
    Recipient,
    SendResult,
)
from app.realtime.hub import publish

log = logging.getLogger(__name__)


def port_account(account: ChannelAccount) -> Account:
    token = decrypt(account.token_encrypted) if account.token_encrypted else None
    return Account(account.type, account.external_id, token, account.waba_id)


async def send_to(
    account: ChannelAccount, contact: Contact, message: OutboundMessage
) -> SendResult:
    """The only way out to a customer, for the inbox, the AI and campaigns."""
    if account.workspace_id != contact.workspace_id:
        raise ValueError("This contact belongs to another business")
    if account.status != "connected":
        raise ChannelUnavailable("Not connected")
    recipient = Recipient(
        external_id=contact.external_id,
        bsuid=contact.bsuid,
        wa_id=contact.wa_id,
        phone=contact.phone_e164,
    )
    return await get_channel().send(port_account(account), recipient, message)


def announce_channel(account: ChannelAccount) -> None:
    """Tells the open browsers. Call it after the commit."""
    publish(account.workspace_id, "channel.updated", {"channel_id": str(account.id)})


async def connection_lost(session: AsyncSession, account: ChannelAccount, reason: str) -> None:
    """Meta doesn't let us in any more. One alert, however often we notice it."""
    await session.refresh(account, with_for_update=True)
    if account.status != "connected":
        await session.commit()
        return
    account.status, account.lost_reason = "needs_reauth", reason
    account.lost_at = datetime.now(UTC)
    await session.commit()
    log.warning("Channel %s lost its connection: %s", account.id, reason)
    announce_channel(account)
    await notify(account.workspace_id, "channel_disconnected", channel=account.type)


async def connection_back(session: AsyncSession, account: ChannelAccount) -> None:
    """Meta says that it works again. Believed only when our app is really subscribed."""
    if account.status != "needs_reauth" or not await receives_messages(port_account(account)):
        return
    account.status, account.lost_reason, account.lost_at = "connected", None, None
    await session.commit()
    announce_channel(account)


async def access_removed(session: AsyncSession, person_id: str) -> None:
    """Meta names the person who removed our app, not the account."""
    accounts = await session.scalars(
        select(ChannelAccount).where(
            ChannelAccount.type != "whatsapp",
            or_(
                ChannelAccount.meta_person_id == person_id, ChannelAccount.external_id == person_id
            ),
            ChannelAccount.status == "connected",
        )
    )
    for account in accounts.all():
        await connection_lost(session, account, "access_removed")


async def account_changed(session: AsyncSession, change: AccountChange) -> bool:
    """News about a WhatsApp Business Account counts for all its numbers. False: not ours."""
    accounts = (
        await session.scalars(
            select(ChannelAccount).where(
                ChannelAccount.type == "whatsapp",
                ChannelAccount.waba_id == change.waba_id,
                ChannelAccount.status != "disconnected",
            )
        )
    ).all()
    if change.phone:
        accounts = [a for a in accounts if re.sub(r"\D", "", a.handle or "") == change.phone]
    for account in accounts:
        if change.event == "lost":
            await connection_lost(session, account, change.reason or "unknown")
        elif change.event == "back":
            await connection_back(session, account)
        elif change.messaging_limit_tier:
            account.messaging_limit_tier = change.messaging_limit_tier
            await session.commit()
            announce_channel(account)
    return bool(accounts)


async def history_moved(
    session: AsyncSession, account: ChannelAccount, progress: HistoryProgress
) -> None:
    """The parts arrive in any order: a late one never reopens a finished import."""
    await session.refresh(account, with_for_update=True)
    if account.history_import_status not in ("done", "not_shared"):
        account.history_import_status = progress.status
    await session.commit()
    announce_channel(account)  # the web app then loads the imported chats too


async def delete_webhooks_about(session: AsyncSession, customer_ids: list[str]) -> None:
    """The stored deliveries that hold this customer's messages. In the caller's transaction.

    Only read ones: an unread one may hold new messages of others, and goes 30 days after it's read.
    """
    for id in customer_ids:
        await session.execute(
            delete(WebhookEvent).where(
                WebhookEvent.processed_at.is_not(None),
                cast(WebhookEvent.payload, Text).contains(f'"{id}"', autoescape=True),
            )
        )


async def receives_messages(account: Account) -> bool:
    """Does Meta send us this account's messages? If not, asks for them once more.

    Why: some connections look fine and bring nothing.
    """
    connector = get_connector()
    if await connector.is_subscribed(account):
        return True
    await connector.subscribe(account)
    return await connector.is_subscribed(account)

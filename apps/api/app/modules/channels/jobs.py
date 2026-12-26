"""What runs by itself: the import of old chats, daily checks, and cleaning up."""

import logging
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_connector
from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.core.secrets import encrypt
from app.jobs.app import job
from app.modules.channels.connection import (
    announce_channel,
    connection_lost,
    port_account,
    receives_messages,
)
from app.modules.channels.models import ChannelAccount, MetaConnectSession, WebhookEvent
from app.ports.channel import ChannelError, TokenInvalid

log = logging.getLogger(__name__)


async def _import_failed(channel_id: str, what: str) -> None:
    if what == "history":
        async with get_sessionmaker()() as session:
            account = await session.get_one(ChannelAccount, UUID(channel_id))
            account.history_import_status = "failed"
            await session.commit()
            announce_channel(account)


@job("meta.coexistence_sync", queue="fast", on_failed=_import_failed)
async def coexistence_sync(channel_id: str, what: Literal["contacts", "history"]) -> None:
    """Asks Meta for the phone's contacts or old chats. They then arrive as webhooks."""
    async with get_sessionmaker()() as session:
        account = await session.get_one(ChannelAccount, UUID(channel_id))
        if account.status == "connected":
            await get_connector().start_import(port_account(account), what)


async def _connected(session: AsyncSession, *where: object) -> list[ChannelAccount]:
    return list(
        await session.scalars(
            select(ChannelAccount).where(ChannelAccount.status == "connected", *where)
        )
    )


@job("meta.refresh_instagram_tokens", queue="slow", cron="0 3 * * *", timezone="Asia/Dubai")
async def refresh_instagram_tokens() -> None:
    """They last 60 days, and one that ended can't be renewed."""
    soon = datetime.now(UTC) + timedelta(days=get_settings().instagram_refresh_days)
    async with get_sessionmaker()() as session:
        ending = ChannelAccount.token_expires_at <= soon
        for account in await _connected(session, ChannelAccount.type == "instagram", ending):
            try:
                token, ends_at = await get_connector().refresh_instagram_token(
                    port_account(account).token
                )
            except TokenInvalid as error:
                await connection_lost(session, account, error.code)
            except ChannelError as error:
                log.warning("Channel %s: token not renewed today: %s", account.id, error)
            else:
                account.token_encrypted, account.token_expires_at = encrypt(token), ends_at
                await session.commit()


@job("meta.check_channels", queue="slow", cron="0 5 * * *", timezone="Asia/Dubai")
async def check_channels() -> None:
    """Some connections end without a word from Meta, most of all Messenger's."""
    async with get_sessionmaker()() as session:
        for account in await _connected(session, ChannelAccount.token_encrypted.is_not(None)):
            try:
                if not await receives_messages(port_account(account)):
                    await connection_lost(session, account, "webhook_not_ready")
                elif account.type == "whatsapp":
                    await _update_quality(session, account)
            except TokenInvalid as error:
                await connection_lost(session, account, error.code)
            except ChannelError as error:
                log.warning("Channel %s: not checked today: %s", account.id, error)


async def _update_quality(session: AsyncSession, account: ChannelAccount) -> None:
    """No webhook tells us Meta's rating of the number."""
    known = port_account(account)
    number = await get_connector().whatsapp_number(known.token, known.external_id)
    if number.quality_rating != account.quality_rating:
        account.quality_rating = number.quality_rating
        await session.commit()
        announce_channel(account)


@job("meta.cleanup_webhook_events", queue="slow", cron="0 4 * * *", timezone="Asia/Dubai")
async def cleanup_webhook_events() -> None:
    """Only the ones we have read: a failed one waits for its replay."""
    old = datetime.now(UTC) - timedelta(days=get_settings().webhook_keep_days)
    async with get_sessionmaker()() as session:
        await session.execute(delete(WebhookEvent).where(WebhookEvent.processed_at < old))
        await session.commit()


@job("meta.cleanup_connect_sessions", queue="slow", cron="0 * * * *")
async def cleanup_connect_sessions() -> None:
    async with get_sessionmaker()() as session:
        ended = MetaConnectSession.expires_at < datetime.now(UTC)
        await session.execute(delete(MetaConnectSession).where(ended))
        await session.commit()

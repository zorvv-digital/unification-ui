"""Connecting, listing and disconnecting the accounts of a business."""

import json
import logging
import secrets
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_connector
from app.core.config import get_settings
from app.core.errors import ApiError, not_found, validation_error
from app.core.secrets import decrypt, encrypt, new_token
from app.jobs.app import enqueue
from app.modules.channels.connection import announce_channel, port_account, receives_messages
from app.modules.channels.models import ChannelAccount, MetaConnectSession
from app.modules.channels.schemas import (
    Channel,
    ChannelList,
    MessengerConnect,
    MessengerPages,
    WhatsAppConnect,
)
from app.modules.identity.access import Access, find_access
from app.modules.identity.models import User
from app.ports.channel import (
    Account,
    ChannelError,
    ChannelUnavailable,
    PermissionMissing,
    RateLimited,
)
from app.ports.connector import CodeInvalid, WhatsAppNumber

log = logging.getLogger(__name__)


@contextmanager
def meta_answers() -> Iterator[None]:
    """What went wrong at Meta, in words for the person."""
    try:
        yield
    except CodeInvalid as exc:
        log.warning("Meta didn't take the code: %s", exc)
        raise ApiError(
            400, "meta_code_invalid", "Meta's confirmation is no longer valid. Connect again."
        ) from exc
    except PermissionMissing as exc:
        log.warning("Meta permission missing: %s", exc)
        raise ApiError(
            400,
            "meta_permission_missing",
            "Meta didn't give us all permissions. Connect again and allow everything it asks.",
        ) from exc
    except (ChannelUnavailable, RateLimited) as exc:
        raise ApiError(
            502, "meta_unavailable", "Meta isn't answering right now. Try again in a few minutes."
        ) from exc
    except ChannelError as exc:
        raise ApiError(400, "meta_error", f"Meta refused it: {exc}. Contact support.") from exc


# The list


async def _out(session: AsyncSession, account: ChannelAccount) -> Channel:
    person = await session.get(User, account.connected_by) if account.connected_by else None
    return Channel(
        **{
            name: getattr(account, name)
            for name in Channel.model_fields
            if name not in ("connected_by",)
        },
        connected_by=Channel.Person(id=person.id, name=person.name) if person else None,
    )


async def list_channels(session: AsyncSession, access: Access) -> ChannelList:
    accounts = await session.scalars(
        select(ChannelAccount)
        .where(ChannelAccount.workspace_id == access.workspace.id)
        .order_by(ChannelAccount.created_at, ChannelAccount.id)
    )
    return ChannelList(items=[await _out(session, account) for account in accounts.all()])


# Connecting


@dataclass(frozen=True)
class _New:
    """An account that Meta let us into, before it is saved."""

    account: Account
    display_name: str
    values: dict[str, Any]


def _in_use() -> ApiError:
    return ApiError(
        409,
        "channel_in_use",
        "This account is connected to another business. Disconnect it there first.",
    )


async def _used_by(session: AsyncSession, type: str, external_id: str) -> UUID | None:
    """The business that has it now. The only place that looks across businesses."""
    return await session.scalar(
        select(ChannelAccount.workspace_id).where(
            ChannelAccount.type == type,
            ChannelAccount.external_id == external_id,
            ChannelAccount.status != "disconnected",
        )
    )


async def _earlier_row(
    session: AsyncSession, workspace_id: UUID, type: str, external_id: str, **lock: bool
) -> ChannelAccount | None:
    """D7: the same account again continues its old chats."""
    find = (
        select(ChannelAccount)
        .where(
            ChannelAccount.workspace_id == workspace_id,
            ChannelAccount.type == type,
            ChannelAccount.external_id == external_id,
        )
        .order_by(ChannelAccount.created_at)
        .limit(1)
    )
    return await session.scalar(find.with_for_update() if lock else find)


async def _check_free(session: AsyncSession, workspace_id: UUID, account: Account) -> None:
    if await _used_by(session, account.type, account.external_id) not in (None, workspace_id):
        raise _in_use()


async def _must_receive(account: Account) -> None:
    """D9: never "Connected" while Meta sends us nothing."""
    await get_connector().subscribe(account)
    if not await receives_messages(account):
        raise ApiError(
            502,
            "webhook_not_ready",
            "Connected to Meta, but messages can't reach us yet. Try again.",
        )


async def _save(
    session: AsyncSession, workspace_id: UUID, user_id: UUID, new: _New
) -> ChannelAccount:
    """In the caller's transaction."""
    account = new.account
    row = await _earlier_row(session, workspace_id, account.type, account.external_id, lock=True)
    if row is None:
        row = ChannelAccount(
            workspace_id=workspace_id, type=account.type, external_id=account.external_id
        )
        session.add(row)
    values = {
        "display_name": new.display_name,
        "waba_id": account.waba_id,
        "token_encrypted": encrypt(account.token),
        "status": "connected",
        "lost_reason": None,
        "lost_at": None,
        "connected_by": user_id,
        "connected_at": datetime.now(UTC),
        "disconnected_at": None,
        **new.values,
    }
    for name, value in values.items():
        setattr(row, name, value)
    try:
        await session.flush()
    except IntegrityError:  # another business was faster by a moment
        await session.rollback()
        raise _in_use() from None
    return row


async def _pick_number(session: AsyncSession, token: str, new: WhatsAppConnect) -> WhatsAppNumber:
    connector = get_connector()
    if new.phone_number_id:
        return await connector.whatsapp_number(token, new.phone_number_id)
    numbers = await connector.whatsapp_numbers(token, new.waba_id)
    if len(numbers) > 1:
        numbers = [
            number
            for number in numbers
            if number.in_phone_app and not await _used_by(session, "whatsapp", number.id)
        ]
    if not numbers:
        raise ApiError(400, "meta_error", "Meta shows no number to connect. Connect again.")
    return numbers[0]


async def connect_whatsapp(session: AsyncSession, access: Access, new: WhatsAppConnect) -> Channel:
    connector = get_connector()
    workspace_id = access.workspace.id
    with meta_answers():
        token = await connector.whatsapp_token(new.code)
        number = await _pick_number(session, token, new)
        account = Account("whatsapp", number.id, token, new.waba_id)
        await _check_free(session, workspace_id, account)
        await _must_receive(account)
        values = {
            "handle": number.phone,
            "quality_rating": number.quality_rating,
            "coexistence": new.coexistence,
            "history_import_status": "pending" if new.coexistence else "none",
        }
        if not new.coexistence:
            # The same PIN when the number comes back: Meta asks for the old one.
            row = await _earlier_row(session, workspace_id, "whatsapp", number.id)
            known = row.pin_encrypted if row else None
            pin = decrypt(known) if known else f"{secrets.randbelow(10**6):06}"
            await connector.register_number(account, pin)
            values["pin_encrypted"] = encrypt(pin)
    row = await _save(session, workspace_id, access.user.id, _New(account, number.name, values))
    if new.coexistence:
        # D8: Meta allows it once, within 24 hours.
        for what in ("contacts", "history"):
            await enqueue(session, "meta.coexistence_sync", channel_id=str(row.id), what=what)
    await session.commit()
    announce_channel(row)
    return await _out(session, row)


def _new_session(access: Access, kind: str, **values: Any) -> MetaConnectSession:
    return MetaConnectSession(
        workspace_id=access.workspace.id,
        user_id=access.user.id,
        kind=kind,
        state=new_token(),
        expires_at=datetime.now(UTC) + timedelta(minutes=get_settings().meta_connect_minutes),
        **values,
    )


async def start_instagram(session: AsyncSession, access: Access) -> str:
    connect = _new_session(access, "instagram")
    session.add(connect)
    await session.commit()
    return get_connector().instagram_login_url(connect.state)


async def finish_instagram(
    session: AsyncSession, state: str, code: str | None, refused: str | None
) -> str:
    """The person comes back from Instagram. Gives the page to open, with how it went."""
    connect = await session.scalar(
        select(MetaConnectSession)
        .where(MetaConnectSession.state == state, MetaConnectSession.kind == "instagram")
        .with_for_update()
    )
    web = get_settings().web_url
    if connect is None:
        return f"{web}/?error=session_expired"
    workspace_id, user_id, expires_at = connect.workspace_id, connect.user_id, connect.expires_at
    await session.delete(connect)  # it works once
    await session.commit()
    page = f"{web}/w/{workspace_id}/settings/channels"
    if expires_at < datetime.now(UTC):
        return f"{page}?error=session_expired"
    if refused or not code:
        return f"{page}?error=access_denied"
    try:
        # Their rights may have changed since they started.
        access = await find_access(session, workspace_id, await session.get_one(User, user_id))
        access.require("channels.manage")
        await _connect_instagram(session, access, code)
    except ApiError as error:
        return f"{page}?error={error.body['error']}"
    return f"{page}?connected=instagram"


async def _connect_instagram(session: AsyncSession, access: Access, code: str) -> None:
    with meta_answers():
        found = await get_connector().instagram_account(code)
        account = Account("instagram", found.id, found.token)
        await _check_free(session, access.workspace.id, account)
        await _must_receive(account)
    values = {
        "handle": found.username,
        "token_expires_at": found.token_expires_at,
        "meta_person_id": found.person_id,
    }
    new = _New(account, f"@{found.username}", values)
    row = await _save(session, access.workspace.id, access.user.id, new)
    await session.commit()
    announce_channel(row)


async def list_pages(session: AsyncSession, access: Access, code: str) -> MessengerPages:
    with meta_answers():
        person_id, pages = await get_connector().facebook_pages(code)
    kept = {
        "person_id": person_id,
        "pages": {page.id: {"name": page.name, "token": page.token} for page in pages},
    }
    connect = _new_session(access, "messenger", payload_encrypted=encrypt(json.dumps(kept)))
    session.add(connect)
    used_by = {page.id: await _used_by(session, "messenger", page.id) for page in pages}
    await session.commit()
    return MessengerPages(
        session_id=connect.id,
        pages=[
            MessengerPages.Page(
                id=page.id,
                name=page.name,
                picture_url=page.picture_url,
                in_use=used_by[page.id] not in (None, access.workspace.id),
            )
            for page in pages
        ],
    )


async def connect_messenger(
    session: AsyncSession, access: Access, new: MessengerConnect
) -> Channel:
    connect = await session.scalar(
        select(MetaConnectSession).where(
            MetaConnectSession.id == new.session_id,
            MetaConnectSession.kind == "messenger",
            MetaConnectSession.workspace_id == access.workspace.id,
            MetaConnectSession.user_id == access.user.id,
            MetaConnectSession.expires_at > func.now(),
        )
    )
    if connect is None:
        raise ApiError(410, "session_expired", "This took too long. Connect Messenger again.")
    kept = json.loads(decrypt(connect.payload_encrypted))
    page = kept["pages"].get(new.page_id)
    if page is None:
        raise validation_error({"page_id": "Choose a Page from the list."})
    account = Account("messenger", new.page_id, page["token"])
    with meta_answers():
        await _check_free(session, access.workspace.id, account)
        await _must_receive(account)
    values = {"meta_person_id": kept["person_id"]}
    row = await _save(
        session, access.workspace.id, access.user.id, _New(account, page["name"], values)
    )
    await session.delete(connect)
    await session.commit()
    announce_channel(row)
    return await _out(session, row)


# Disconnecting


async def disconnect(session: AsyncSession, access: Access, channel_id: UUID) -> None:
    """D7: the old chats stay, read-only."""
    row = await session.scalar(
        select(ChannelAccount)
        .where(ChannelAccount.id == channel_id, ChannelAccount.workspace_id == access.workspace.id)
        .with_for_update()
    )
    if row is None:
        raise not_found()
    if row.status == "disconnected":
        return
    account = port_account(row)
    # Meta's WhatsApp webhooks belong to the whole account: another number of it may need them.
    shared = row.waba_id is not None and await session.scalar(
        select(ChannelAccount.id)
        .where(
            ChannelAccount.waba_id == row.waba_id,
            ChannelAccount.id != row.id,
            ChannelAccount.status != "disconnected",
        )
        .limit(1)
    )
    row.token_encrypted = row.token_expires_at = row.lost_reason = row.lost_at = None
    row.status, row.disconnected_at = "disconnected", datetime.now(UTC)
    await session.commit()
    announce_channel(row)
    if account.token and not shared:
        try:
            await get_connector().unsubscribe(account)
        except ChannelError as error:
            # What still arrives is ignored, because the channel is disconnected here.
            log.warning("Channel %s: Meta didn't stop its messages: %s", row.id, error)

"""Sending through a business's account, and losing the connection."""

from uuid import UUID

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_channel
from app.jobs.app import GiveUp
from app.modules.channels import connection
from app.modules.channels.connection import connection_lost, send_to
from app.modules.channels.models import ChannelAccount
from app.modules.contacts.models import Contact
from app.modules.inbox.jobs import download_media
from app.modules.inbox.models import Attachment
from app.ports.channel import ChannelUnavailable, OutboundMessage, TokenInvalid
from tests.chats import account_of, customer, leaves, messages, only_chat, reply, sent

HELLO = OutboundMessage("text", "Hello")


async def contact_of(session: AsyncSession, wid: str) -> Contact:
    return await session.scalar(select(Contact).where(Contact.workspace_id == UUID(wid)))


@pytest.fixture(autouse=True)
def nothing_sent_yet() -> None:
    get_channel().sent.clear()


@pytest.fixture
def alerts(monkeypatch: pytest.MonkeyPatch) -> list[tuple]:
    found: list[tuple] = []

    async def notify(workspace_id: UUID, kind: str, **data: str) -> None:
        found.append((str(workspace_id), kind, data))

    monkeypatch.setattr(connection, "notify", notify)
    return found


async def test_disconnected(a: str, session: AsyncSession) -> None:
    await (await customer(a)).writes("Hi")
    account = await account_of(a, "whatsapp")
    for status in ("disconnected", "needs_reauth"):
        account.status = status
        with pytest.raises(ChannelUnavailable):
            await send_to(account, await contact_of(session, a), HELLO)
    assert sent() == []


async def test_cross_business(a: str, b: str, session: AsyncSession) -> None:
    await (await customer(b)).writes("Hi")
    with pytest.raises(ValueError):
        await send_to(await account_of(a, "whatsapp"), await contact_of(session, b), HELLO)
    assert sent() == []


async def test_token_invalid(omar, a: str, session: AsyncSession, alerts: list) -> None:
    """The reply fails, the channel is lost, and the admin hears it once."""
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    get_channel().failures.append(TokenInvalid("Expired"))
    await leaves(await reply(omar, a, chat["id"]))
    account = await session.get(ChannelAccount, (await account_of(a, "whatsapp")).id)
    assert (account.status, account.lost_reason) == ("needs_reauth", "token_invalid")
    [answer, _] = await messages(omar, a, chat["id"])
    assert answer["error"]["message"] == "Not sent: WhatsApp is disconnected."
    await connection_lost(session, account, "access_removed")
    assert account.lost_reason == "token_invalid"
    assert alerts == [(a, "channel_disconnected", {"channel": "whatsapp"})]


async def test_token_invalid_while_loading_a_file(
    a: str, session: AsyncSession, alerts: list, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def get_media(*_: object) -> None:
        raise TokenInvalid("Expired")

    monkeypatch.setattr(get_channel(), "get_media", get_media)
    photo = {"ref": "m1", "mime": "image/jpeg"}
    await (await customer(a)).writes(type="image", media=photo)
    file = await session.scalar(select(Attachment.id))
    with pytest.raises(GiveUp):
        await download_media(str(file))
    account = await session.get(ChannelAccount, (await account_of(a, "whatsapp")).id)
    assert account.status == "needs_reauth"
    assert len(alerts) == 1

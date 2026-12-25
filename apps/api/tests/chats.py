"""Customers who write, for tests: `await customer(a, "instagram", "Sara").writes("Hi")`."""

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select

from app.adapters.registry import get_channel
from app.core.db import get_sessionmaker
from app.modules.channels.models import ChannelAccount, WebhookEvent
from app.modules.channels.service import add_test_channels
from app.modules.inbox.jobs import process_event, send_message
from app.modules.inbox.models import Message
from tests.people import Person

HOUR, DAY = timedelta(hours=1), timedelta(days=1)


def ago(time: timedelta) -> datetime:
    return datetime.now(UTC) - time


async def receive(**event: Any) -> None:
    """A platform delivers something: stored, then processed like the job does."""
    payload = json.loads(json.dumps(event, default=str))
    body = hashlib.sha256(f"{payload}{uuid4()}".encode()).hexdigest()
    async with get_sessionmaker()() as session:
        row = WebhookEvent(object="test", body_sha256=body, payload=payload)
        session.add(row)
        await session.commit()
    await process_event(str(row.id))


async def account_of(wid: str, channel: str) -> ChannelAccount:
    async with get_sessionmaker()() as session:
        await add_test_channels(session, UUID(wid))
        return await session.scalar(
            select(ChannelAccount).where(
                ChannelAccount.workspace_id == UUID(wid), ChannelAccount.type == channel
            )
        )


@dataclass
class Customer:
    account: ChannelAccount
    ids: dict[str, str]

    async def writes(
        self, text: str | None = None, *, at: datetime | None = None, **more: Any
    ) -> str:
        """Returns the platform's id of the message."""
        external_id = more.pop("external_id", f"in.{uuid4()}")
        message = {
            "account_type": self.account.type,
            "account_external_id": self.account.external_id,
            "external_id": external_id,
            "customer": self.ids,
            "type": "text",
            "text": text,
            "sent_at": (at or datetime.now(UTC)).isoformat(),
            **more,
        }
        await receive(messages=[message])
        return external_id

    async def status(self, external_id: str, status: str, **more: Any) -> None:
        await receive(statuses=[self.about(external_id, status=status, **more)])

    async def deletes(self, external_id: str) -> None:
        await receive(deleted=[self.about(external_id)])

    def about(self, external_id: str, **more: Any) -> dict[str, Any]:
        return {
            "account_type": self.account.type,
            "account_external_id": self.account.external_id,
            "external_id": external_id,
            **more,
        }


async def customer(wid: str, channel: str = "whatsapp", name: str = "Sara") -> Customer:
    account = await account_of(wid, channel)
    number = int(hashlib.sha256(name.encode()).hexdigest(), 16)
    ids = {"name": name}
    if channel == "whatsapp":
        ids["wa_id"] = f"97150{number % 10**7:07}"
    else:
        ids["external_id"] = str(number % 10**12)
    return Customer(account, ids)


async def chats(who: Person, wid: str, **query: Any) -> list[dict]:
    response = await who.get(f"/workspaces/{wid}/conversations", **query)
    assert response.status_code == 200, response.text
    return response.json()["items"]


async def only_chat(who: Person, wid: str) -> dict:
    [chat] = await chats(who, wid)
    return chat


async def messages(who: Person, wid: str, chat_id: str) -> list[dict]:
    """Newest first."""
    response = await who.get(f"/workspaces/{wid}/conversations/{chat_id}/messages")
    assert response.status_code == 200, response.text
    return response.json()["items"]


async def reply(who: Person, wid: str, chat_id: str, text: str = "Hello", **more: Any):
    """Queues a reply and gives the raw answer. `leaves()` then sends it."""
    body = {"type": "text", "text": text, "client_id": str(uuid4()), **more}
    return await who.post(f"/workspaces/{wid}/conversations/{chat_id}/messages", body)


async def leaves(answer: Any) -> str | None:
    """The job sends a queued message. Returns the platform's id."""
    assert answer.status_code == 202, answer.text
    await send_message(answer.json()["id"])
    async with get_sessionmaker()() as session:
        return (await session.get_one(Message, UUID(answer.json()["id"]))).external_id


def sent() -> list:
    """What left through the test channel: (account, recipient, message)."""
    return get_channel().sent

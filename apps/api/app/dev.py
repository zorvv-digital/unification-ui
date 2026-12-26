"""Development commands that play the customer while Meta isn't connected.

uv run python -m app.dev demo
uv run python -m app.dev create-channels <business id>
uv run python -m app.dev create-agent <business id>
uv run python -m app.dev add-message <business id> whatsapp "Sara" --text "Hi" --days-ago 2
"""

import argparse
import asyncio
import hashlib
import mimetypes
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.core.tables  # noqa: F401
import app.jobs.registry  # noqa: F401
from app.adapters.registry import get_storage
from app.core.config import get_settings
from app.core.db import get_engine, get_sessionmaker
from app.demo import OMAR, SARA, make_demo
from app.jobs.app import enqueue
from app.modules.ai.service import add_test_agent
from app.modules.channels.models import ChannelAccount, WebhookEvent
from app.modules.channels.service import add_test_channels
from app.ports.channel import InboundEvent, InboundMessage, Media, Recipient


def read_command(words: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m app.dev")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="a shop with a team, chats and products")
    business = {"type": UUID, "help": "id of the business: in the web address after /w/"}
    channels = commands.add_parser("create-channels", help="connect one test channel of each kind")
    channels.add_argument("business", **business)
    agent = commands.add_parser("create-agent", help="an AI agent, so the AI can be switched on")
    agent.add_argument("business", **business)
    message = commands.add_parser("add-message", help="a customer writes")
    message.add_argument("business", **business)
    message.add_argument("channel", choices=["whatsapp", "instagram", "messenger"])
    message.add_argument("customer", help="a name; the same name is the same customer")
    message.add_argument("--text")
    message.add_argument("--image", type=Path, help="path of a JPG or PNG")
    message.add_argument("--days-ago", type=float, default=0, help="for example 2, or 0.5")
    return parser.parse_args(words)


async def run(options: argparse.Namespace) -> None:
    if get_settings().environment == "production":
        raise SystemExit("These commands are only for development.")
    async with get_sessionmaker()() as session:
        if options.command == "demo":
            await _demo(session)
        elif options.command == "create-channels":
            await add_test_channels(session, options.business)
            print("WhatsApp, Instagram and Messenger are connected (test channels).")
        elif options.command == "create-agent":
            await add_test_agent(session, options.business)
            print("The agent is ready. Now switch the AI on in the settings of the business.")
        else:
            await _add_message(session, options)
            print(f"{options.customer} wrote on {options.channel}.")


async def _demo(session: AsyncSession) -> None:
    api = f"{get_settings().api_url}/api/v1"

    async def add_message(session: AsyncSession, message: argparse.Namespace) -> None:
        await add_test_channels(session, message.business)
        await _add_message(session, message)

    async with httpx.AsyncClient(base_url=api) as client:
        try:
            made = await make_demo(client, session, add_message)
        except httpx.ConnectError:
            raise SystemExit("Start the API first: the demo uses it.") from None
    print("The demo shop is ready." if made else "The demo shop is already there.")
    for who, email in (("the admin", OMAR), ("a salesperson", SARA)):
        print(f"Open it as {who}: {api}/local-login/as?email={email}")


def _customer(channel: str, name: str) -> Recipient:
    """The same ids for the same name, so the next message lands in the same chat."""
    number = int(hashlib.sha256(name.encode()).hexdigest(), 16)
    if channel == "whatsapp":
        return Recipient(name=name, wa_id=f"97150{number % 10**7:07}")
    return Recipient(name=name, external_id=str(number % 10**12))


async def _add_message(session: AsyncSession, options: argparse.Namespace) -> None:
    if not options.text and not options.image:
        raise SystemExit("Give --text, --image or both.")
    account = await session.scalar(
        select(ChannelAccount).where(
            ChannelAccount.workspace_id == options.business, ChannelAccount.type == options.channel
        )
    )
    if account is None:
        raise SystemExit("This business has no channels yet: run create-channels first.")
    media = None
    if options.image:
        mime = mimetypes.guess_type(options.image)[0] or "image/jpeg"
        media = Media(ref=f"test-media/{uuid4()}{options.image.suffix}", mime=mime)
        await get_storage().save(media.ref, options.image.read_bytes(), mime)
    message = InboundMessage(
        account_type=options.channel,
        account_external_id=account.external_id,
        external_id=f"test.{uuid4()}",
        customer=_customer(options.channel, options.customer),
        type="image" if media else "text",
        text=options.text,
        media=media,
        sent_at=datetime.now(UTC) - timedelta(days=options.days_ago),
    )
    # The same way as a real message: stored first, then a job of the running API reads it.
    payload = InboundEvent(messages=[message]).model_dump(mode="json")
    event = WebhookEvent(
        object="test",
        body_sha256=hashlib.sha256(str(payload).encode()).hexdigest(),
        payload=payload,
    )
    session.add(event)
    await session.flush()
    await enqueue(session, "inbox.process_event", event_id=str(event.id))
    await session.commit()


async def main() -> None:
    await run(read_command())
    await get_engine().dispose()


if __name__ == "__main__":
    asyncio.run(main())

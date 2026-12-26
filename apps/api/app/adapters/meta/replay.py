"""Reads stored webhooks again, after the reason why they failed is fixed.

uv run python -m app.adapters.meta.replay <event id>
uv run python -m app.adapters.meta.replay --failed
"""

import argparse
import asyncio
from uuid import UUID

from sqlalchemy import select

import app.core.tables
import app.jobs.registry  # noqa: F401
from app.core.db import get_engine, get_sessionmaker
from app.jobs.app import enqueue
from app.modules.channels.models import WebhookEvent


async def replay(event_id: UUID | None) -> int:
    """The running API does the work, so open screens update too. Every message is saved once."""
    failed = select(WebhookEvent.id).where(
        WebhookEvent.processed_at.is_(None), WebhookEvent.error.is_not(None)
    )
    one = select(WebhookEvent.id).where(WebhookEvent.id == event_id)
    async with get_sessionmaker()() as session:
        ids = (await session.scalars(one if event_id else failed)).all()
        for id in ids:
            await enqueue(session, "inbox.process_event", event_id=str(id))
        await session.commit()
    return len(ids)


async def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.adapters.meta.replay")
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("event_id", type=UUID, nargs="?")
    which.add_argument("--failed", action="store_true", help="all that failed")
    count = await replay(parser.parse_args().event_id)
    print(f"{count} will be read again by the running API.")
    await get_engine().dispose()


if __name__ == "__main__":
    asyncio.run(main())

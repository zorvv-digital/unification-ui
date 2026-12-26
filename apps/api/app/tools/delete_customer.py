"""A customer asked us to delete their data. First check that the request is really from them.

uv run python -m app.tools.delete_customer --workspace <business id> --contact <contact id>

It shows what it will delete and asks. After that it can't be undone. "Delete contact" in the app
only hides a contact.
"""

import argparse
import asyncio
from collections.abc import Callable
from uuid import UUID

import app.core.tables  # noqa: F401
from app.adapters.registry import get_storage
from app.core.db import get_engine, get_sessionmaker
from app.modules.channels.connection import delete_webhooks_about
from app.modules.contacts.service import delete_for_good, find_for_deletion, lock
from app.modules.identity.models import Workspace
from app.modules.inbox.links import count_chats, delete_chats

WORD = "DELETE"


async def delete_customer(workspace_id: UUID, contact_id: UUID, ask: Callable[[str], str]) -> bool:
    """False: the person didn't confirm, and nothing is deleted."""
    async with get_sessionmaker()() as session:
        workspace = await session.get(Workspace, workspace_id)
        contact = await find_for_deletion(session, workspace_id, contact_id)
        if workspace is None or contact is None:
            raise SystemExit("This business has no such contact.")
        chats, messages, files = await count_chats(session, contact.id)
        await session.commit()  # gives the connection back while the person reads
        ids = [contact.bsuid, contact.wa_id, contact.external_id]
        print(f"Business: {workspace.name}")
        print(f"Customer: {contact.name or contact.profile_name or contact.username or 'no name'}")
        print(f"Known as: {', '.join(filter(None, [contact.phone_e164, contact.username, *ids]))}")
        print(f"Chats: {chats} · messages: {messages} · files: {files}")
        if ask(f"Type {WORD} to delete all of it for good: ").strip() != WORD:
            print("Nothing was deleted.")
            return False
        await lock(session, contact)
        keys = await delete_chats(session, contact.id)
        await delete_webhooks_about(session, [id for id in ids if id])
        await delete_for_good(session, contact)
        await session.commit()
    for key in keys:  # last: a file can't come back if the database refused
        await get_storage().delete(key)
    print("Deleted.")
    return True


async def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.tools.delete_customer")
    parser.add_argument("--workspace", type=UUID, required=True, help="in the address after /w/")
    parser.add_argument("--contact", type=UUID, required=True)
    options = parser.parse_args()
    await delete_customer(options.workspace, options.contact, input)
    await get_engine().dispose()


if __name__ == "__main__":
    asyncio.run(main())

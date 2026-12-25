"""Commands for us, on the server.

uv run python -m app.cli make-platform-admin <email>
"""

import argparse
import asyncio

from sqlalchemy import update

import app.core.tables  # noqa: F401
from app.core.db import get_engine, get_sessionmaker
from app.modules.identity.models import User


async def make_platform_admin(email: str) -> None:
    """T1: the only way to open the admin panel to someone. The app itself can't."""
    async with get_sessionmaker()() as session:
        found = await session.scalar(
            update(User)
            .where(User.email == email.lower())
            .values(is_platform_admin=True)
            .returning(User.id)
        )
        await session.commit()
    if found is None:
        raise SystemExit(f"No account for {email}. This person must log in once first.")
    print(f"{email} can open the admin panel.")


async def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("make-platform-admin", help="for our own team only")
    command.add_argument("email")
    await make_platform_admin(parser.parse_args().email)
    await get_engine().dispose()


if __name__ == "__main__":
    asyncio.run(main())

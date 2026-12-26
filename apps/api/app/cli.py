"""Commands for us, on the server.

uv run python -m app.cli make-platform-admin <email>
uv run python -m app.cli set-ai-model openai gpt-6.1-terra --reasoning-effort low
"""

import argparse
import asyncio
from getpass import getpass
from uuid import UUID

from sqlalchemy import update

import app.core.tables  # noqa: F401
from app.adapters.llm.providers import ADDRESSES
from app.core.db import get_engine, get_sessionmaker
from app.modules.ai.llm_settings import set_model
from app.modules.identity.models import User, Workspace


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


async def set_ai_model(options: argparse.Namespace) -> None:
    async with get_sessionmaker()() as session:
        if options.workspace and await session.get(Workspace, options.workspace) is None:
            raise SystemExit("There is no such business.")
        params = {
            "reasoning_effort": options.reasoning_effort,
            "temperature": options.temperature,
        }
        await set_model(
            session,
            options.workspace,
            provider=options.provider,
            model=options.model,
            params={name: value for name, value in params.items() if value is not None},
            key=getpass(f"Key of {options.provider} (empty: keep the one we have): ").strip(),
        )
    whose = "this business" if options.workspace else "every business without its own model"
    print(f"{options.provider} {options.model} is set for {whose}.")


def read_command(words: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    admin = commands.add_parser("make-platform-admin", help="for our own team only")
    admin.add_argument("email")
    model = commands.add_parser("set-ai-model", help="which AI answers; asks for the key")
    model.add_argument("provider", choices=list(ADDRESSES))
    model.add_argument("model", help="the provider's name for it; it must be able to read images")
    model.add_argument("--workspace", type=UUID, help="only for this business")
    model.add_argument("--reasoning-effort")
    model.add_argument("--temperature", type=float)
    return parser.parse_args(words)


async def run(options: argparse.Namespace) -> None:
    if options.command == "make-platform-admin":
        await make_platform_admin(options.email)
    else:
        await set_ai_model(options)


async def main() -> None:
    await run(read_command())
    await get_engine().dispose()


if __name__ == "__main__":
    asyncio.run(main())

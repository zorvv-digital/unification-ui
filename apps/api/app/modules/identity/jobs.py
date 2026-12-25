"""Emails of the team page."""

from datetime import UTC, datetime
from uuid import UUID

from app.adapters.registry import get_email_sender
from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.core.secrets import new_token, token_hash
from app.jobs.app import job
from app.modules.identity.models import Invite, Workspace


async def _invite_failed(invite_id: str) -> None:
    async with get_sessionmaker()() as session:
        invite = await session.get_one(Invite, UUID(invite_id))
        invite.email_failed = True
        await session.commit()


@job("email.send_invite", queue="fast", on_failed=_invite_failed)
async def send_invite(invite_id: str) -> None:
    """Makes the link and sends it.

    The token is made here and not when the person clicks "Invite". Why: the arguments of a job
    are stored and logged, and we never keep a token anywhere, only its hash.
    """
    async with get_sessionmaker()() as session:
        invite = await session.get_one(Invite, UUID(invite_id))
        if invite.status != "pending" or invite.expires_at < datetime.now(UTC):
            return
        workspace = await session.get_one(Workspace, invite.workspace_id)
        token = new_token()
        invite.token_hash = token_hash(token)
        await session.commit()

    days = get_settings().invite_days
    await get_email_sender().send(
        invite.email,
        f"Join {workspace.name}",
        f"You're invited to join {workspace.name}.\n\n"
        f"Open this link and sign in with your Google account {invite.email}:\n"
        f"{get_settings().web_url}/invite/{token}\n\n"
        f"The link works for {days} days.",
    )

"""Our own panel. The only module that reads across businesses: counts and settings, no chats."""

from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import Depends
from sqlalchemy import Select, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import not_found
from app.core.paging import cut_page, page_query
from app.core.schemas import Page, changes
from app.modules.admin.schemas import AdminWorkspace, Limits, LimitsChange, Usage
from app.modules.channels.models import ChannelAccount
from app.modules.identity.access import LoggedIn
from app.modules.identity.models import User, Workspace
from app.modules.plans.service import LIMIT_KEYS, LimitKey, count_usage, get_usage, set_limits

OUR_TIMEZONE = ZoneInfo("Asia/Dubai")


async def _get_platform_admin(caller: LoggedIn) -> User:
    """T2: for everyone else the panel doesn't exist."""
    if not caller.user.is_platform_admin:
        raise not_found()
    return caller.user


PlatformAdmin = Annotated[User, Depends(_get_platform_admin)]


def _this_month() -> tuple[datetime, datetime]:
    now = datetime.now(UTC).astimezone(OUR_TIMEZONE)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0), now


async def _usage(session: AsyncSession, workspace_id: UUID, key: LimitKey) -> Usage:
    used, limit = await get_usage(session, workspace_id, key)
    return Usage(used=used, limit=limit)


async def _channels(session: AsyncSession, workspace_id: UUID) -> AdminWorkspace.Channels:
    rows = await session.execute(
        select(ChannelAccount.type, ChannelAccount.status).where(
            ChannelAccount.workspace_id == workspace_id
        )
    )
    accounts = [tuple(row) for row in rows]
    connected = [type for type, status in accounts if status == "connected"]
    # A lost connection always counts; one that was ended only if nothing took its place.
    missing = {
        type
        for type, status in accounts
        if status == "needs_reauth" or (status == "disconnected" and type not in connected)
    }
    return AdminWorkspace.Channels(connected=len(connected), disconnected=sorted(missing))


async def _out(session: AsyncSession, workspace: Workspace, owner_email: str) -> AdminWorkspace:
    return AdminWorkspace(
        id=workspace.id,
        name=workspace.name,
        owner_email=owner_email,
        members=await _usage(session, workspace.id, "members"),
        ai_replies_this_month=await count_usage(session, workspace.id, "ai_reply", *_this_month()),
        channels=await _channels(session, workspace.id),
        status=workspace.status,
    )


def _workspaces() -> Select:
    return select(Workspace, User.email).join(User, Workspace.owner_id == User.id)


async def list_workspaces(
    session: AsyncSession, q: str | None, cursor: str | None
) -> Page[AdminWorkspace]:
    query = _workspaces()
    if q:
        query = query.where(
            or_(
                Workspace.name.icontains(q, autoescape=True),
                User.email.icontains(q, autoescape=True),
            )
        )
    query = page_query(query, Workspace.created_at, Workspace.id, cursor, newest_first=True)
    rows, next_cursor = cut_page(
        (await session.execute(query)).all(), lambda row: (row[0].created_at, row[0].id)
    )
    # A few small queries per row: fine for a page that only we open.
    items = [await _out(session, workspace, email) for workspace, email in rows]
    return Page(items=items, next_cursor=next_cursor)


async def _find(session: AsyncSession, workspace_id: UUID) -> tuple[Workspace, str]:
    row = (await session.execute(_workspaces().where(Workspace.id == workspace_id))).one_or_none()
    if row is None:
        raise not_found()
    return row


async def get_limits(session: AsyncSession, workspace_id: UUID) -> Limits:
    await _find(session, workspace_id)
    return Limits(**{key: await _usage(session, workspace_id, key) for key in LIMIT_KEYS})


async def change_limits(
    session: AsyncSession, admin: User, workspace_id: UUID, change: LimitsChange
) -> Limits:
    await _find(session, workspace_id)
    await set_limits(session, workspace_id, changes(change, *LIMIT_KEYS), set_by=admin.id)
    await session.commit()
    return await get_limits(session, workspace_id)


async def set_blocked(
    session: AsyncSession, admin: User, workspace_id: UUID, blocked: bool
) -> AdminWorkspace:
    """Deletes nothing. Every call of the business is refused in `find_access`."""
    workspace, email = await _find(session, workspace_id)
    if blocked != (workspace.status == "blocked"):
        workspace.status = "blocked" if blocked else "active"
        workspace.blocked_at = datetime.now(UTC) if blocked else None
        workspace.blocked_by = admin.id if blocked else None
        await session.commit()
    return await _out(session, workspace, email)

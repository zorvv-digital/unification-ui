"""Businesses and the people in them. Other features call only this file."""

from datetime import UTC, datetime, timedelta
from uuid import UUID
from zoneinfo import available_timezones

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import not_found, validation_error
from app.modules.identity.access import ALL_PERMISSIONS, Access
from app.modules.identity.models import Membership, User, Workspace
from app.modules.identity.schemas import (
    JoinedWorkspace,
    Me,
    NewWorkspace,
    Permission,
    WorkspaceSettings,
    WorkspaceSettingsChange,
)
from app.modules.playground.versions import start_agent
from app.modules.tagging.service import add_default_tags


def permissions_of(membership: Membership) -> list[Permission]:
    if membership.role == "owner":
        return ALL_PERMISSIONS
    return [key for key in ALL_PERMISSIONS if key in membership.permissions]


async def get_me(session: AsyncSession, user: User) -> Me:
    rows = await session.execute(
        select(Membership, Workspace)
        .join(Workspace)
        .where(Membership.user_id == user.id, Membership.status == "active")
        .order_by(Membership.last_used_at.desc().nulls_last(), Workspace.created_at.desc())
    )
    return Me(
        user=Me.User(
            id=user.id,
            name=user.name,
            email=user.email,
            email_verified=user.email_verified_at is not None,
            is_platform_admin=user.is_platform_admin,
        ),
        workspaces=[
            Me.Workspace(
                id=workspace.id,
                name=workspace.name,
                role=membership.role,
                status=workspace.status,
                timezone=workspace.timezone,
                permissions=permissions_of(membership),
                last_used_at=membership.last_used_at,
            )
            for membership, workspace in rows
        ],
    )


async def set_current_workspace(session: AsyncSession, user: User, workspace_id: UUID) -> None:
    membership = await session.scalar(
        select(Membership).where(
            Membership.workspace_id == workspace_id,
            Membership.user_id == user.id,
            Membership.status == "active",
        )
    )
    if membership is None:
        raise not_found()
    membership.last_used_at = datetime.now(UTC)
    await session.commit()


async def create_workspace(session: AsyncSession, user: User, new: NewWorkspace) -> JoinedWorkspace:
    if not new.accepted_terms:
        raise validation_error({"accepted_terms": "Accept the Terms to continue."})
    now = datetime.now(UTC)
    # Locked, so the second of two clicks waits here and then finds the first one's business.
    user = await session.get_one(User, user.id, with_for_update=True, populate_existing=True)
    double_click = now - timedelta(seconds=get_settings().same_workspace_seconds)
    workspace = await session.scalar(
        select(Workspace)
        .where(
            Workspace.owner_id == user.id,
            Workspace.name == new.name,
            Workspace.created_at > double_click,
        )
        .limit(1)
    )
    if workspace is None:
        user.terms_accepted_at = user.terms_accepted_at or now
        workspace = Workspace(name=new.name, owner_id=user.id)
        session.add(workspace)
        await session.flush()
        session.add(
            Membership(workspace_id=workspace.id, user_id=user.id, role="owner", last_used_at=now)
        )
        await start_agent(session, workspace)
        add_default_tags(session, workspace)
    await session.commit()
    return JoinedWorkspace(id=workspace.id, name=workspace.name, role="owner")


async def change_workspace(
    session: AsyncSession, access: Access, change: WorkspaceSettingsChange
) -> WorkspaceSettings:
    workspace = access.workspace
    if change.timezone is not None and change.timezone not in available_timezones():
        raise validation_error({"timezone": "Choose a timezone from the list."})
    workspace.name = change.name or workspace.name
    workspace.timezone = change.timezone or workspace.timezone
    await session.commit()
    return WorkspaceSettings(id=workspace.id, name=workspace.name, timezone=workspace.timezone)

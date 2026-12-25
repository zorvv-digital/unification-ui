"""Who is calling, which business they are in and what they may do there. Asked on every request."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated, get_args
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_auth_provider
from app.core.db import Session
from app.core.errors import ApiError, not_authenticated, not_found
from app.modules.identity.models import Membership, User, Workspace
from app.modules.identity.schemas import Permission
from app.ports.auth import AuthProvider, Identity, InvalidToken

ALL_PERMISSIONS: list[Permission] = list(get_args(Permission))
STANDARD_PERMISSIONS: list[Permission] = [
    "chats.view_history",
    "chats.reply",
    "contacts.view_phone",
]


@dataclass(frozen=True)
class Caller:
    user: User
    signed_in_with_google: bool


@dataclass(frozen=True)
class Access:
    """An active member in one business."""

    user: User
    workspace: Workspace
    membership: Membership

    @property
    def is_owner(self) -> bool:
        return self.membership.role == "owner"

    def can(self, permission: Permission) -> bool:
        return self.is_owner or permission in self.membership.permissions

    def may_see_chat_of(self, started_at: datetime | None) -> bool:
        """R1: without it, only chats that began after the person joined."""
        return (
            started_at is None
            or self.can("chats.view_history")
            or started_at >= self.membership.joined_at
        )

    def require(self, permission: Permission) -> None:
        if not self.can(permission):
            raise forbidden(permission)


def forbidden(permission: str) -> ApiError:
    return ApiError(
        403,
        "forbidden",
        "You don't have permission to do this. Ask your admin.",
        permission=permission,
    )


async def _save_user(session: AsyncSession, identity: Identity) -> User:
    """T2: our own row, made on the first call and kept in step with the login."""
    user = await session.get(User, identity.id)
    changed = user is None
    if user is None:
        await session.execute(
            insert(User)
            .values(id=identity.id, email=identity.email, name=identity.name)
            .on_conflict_do_nothing(index_elements=[User.id])  # two first calls at once
        )
        user = await session.get_one(User, identity.id)
    if user.email != identity.email:
        user.email, changed = identity.email, True
    if identity.email_verified and not user.email_verified_at:
        user.email_verified_at, changed = datetime.now(UTC), True
    if changed:
        await session.commit()
    return user


async def get_caller(
    session: Session,
    provider: Annotated[AuthProvider, Depends(get_auth_provider)],
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
    ],
) -> Caller:
    if credentials is None:
        raise not_authenticated()
    try:
        identity = await provider.verify(credentials.credentials)
    except InvalidToken as exc:
        raise not_authenticated() from exc
    return Caller(await _save_user(session, identity), identity.signed_in_with_google)


LoggedIn = Annotated[Caller, Depends(get_caller)]


async def find_access(session: AsyncSession, workspace_id: UUID, user: User) -> Access:
    """The only door to a business's data. Not a member = 404: never reveals that it exists."""
    row = (
        await session.execute(
            select(Membership, Workspace)
            .join(Workspace)
            .where(
                Membership.workspace_id == workspace_id,
                Membership.user_id == user.id,
                Membership.status == "active",
            )
        )
    ).one_or_none()
    if row is None:
        raise not_found()
    membership, workspace = row
    if workspace.status == "blocked":
        raise ApiError(403, "workspace_blocked", "Your account is blocked. Contact us.")
    return Access(user, workspace, membership)


async def get_access(session: AsyncSession, workspace_id: UUID, user: User) -> Access:
    """For a call by a person: also keeps "last active"."""
    access = await find_access(session, workspace_id, user)
    membership = access.membership
    now = datetime.now(UTC)
    if not membership.last_active_at or now - membership.last_active_at > timedelta(minutes=1):
        membership.last_active_at = now
        await session.commit()
    return access


async def _get_member(wid: UUID, session: Session, caller: LoggedIn) -> Access:
    return await get_access(session, wid, caller.user)


Member = Annotated[Access, Depends(_get_member)]


async def _get_owner(access: Member) -> Access:
    if not access.is_owner:
        raise forbidden("owner")
    return access


Owner = Annotated[Access, Depends(_get_owner)]


def allowed_to(permission: Permission) -> Callable[..., Awaitable[Access]]:
    """`Annotated[Access, Depends(allowed_to("contacts.export"))]`"""

    async def check(access: Member) -> Access:
        access.require(permission)
        return access

    return check

"""The team page: members and invites."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import ApiError, not_found
from app.core.secrets import new_token, token_hash
from app.jobs.app import enqueue
from app.modules.identity.access import STANDARD_PERMISSIONS, Access, Caller
from app.modules.identity.models import Invite, Membership, User, Workspace
from app.modules.identity.schemas import (
    Invite as InviteOut,
)
from app.modules.identity.schemas import (
    InvitePreview,
    JoinedWorkspace,
    MemberName,
    MemberNames,
    NewInvite,
    Permission,
    Seats,
    Team,
)
from app.modules.identity.schemas import (
    Member as MemberOut,
)
from app.modules.identity.service import permissions_of
from app.modules.inbox.links import announce, count_assigned, unassign_all
from app.modules.plans.service import get_usage, register_counter, require_limit


def _open_invites(workspace_id: UUID):
    return (
        Invite.workspace_id == workspace_id,
        Invite.status == "pending",
        Invite.expires_at > func.now(),
    )


async def _count_seats(session: AsyncSession, workspace_id: UUID) -> int:
    """V3: waiting invites count too, so the limit can't be passed when all accept."""
    members = select(func.count()).where(
        Membership.workspace_id == workspace_id, Membership.status == "active"
    )
    invites = select(func.count()).where(*_open_invites(workspace_id))
    return await session.scalar(select(members.scalar_subquery() + invites.scalar_subquery()))


register_counter("members", _count_seats)


def _member(membership: Membership, user: User, assigned_chats: int) -> MemberOut:
    return MemberOut(
        id=membership.id,
        name=user.name,
        email=user.email,
        role=membership.role,
        status=membership.status,
        last_active_at=membership.last_active_at,
        permissions=permissions_of(membership),
        assigned_chats=assigned_chats,
    )


def _invite(invite: Invite) -> InviteOut:
    return InviteOut.model_validate(invite, from_attributes=True)


async def get_team(session: AsyncSession, access: Access) -> Team:
    workspace_id = access.workspace.id
    members = await session.execute(
        select(Membership, User)
        .join(User)
        .where(Membership.workspace_id == workspace_id)
        .order_by(case((Membership.role == "owner", 0), else_=1), Membership.joined_at)
    )
    invites = await session.scalars(
        select(Invite)
        .where(Invite.workspace_id == workspace_id, Invite.status == "pending")
        .order_by(Invite.created_at.desc())
    )
    used, limit = await get_usage(session, workspace_id, "members")
    chats = await count_assigned(session, workspace_id)
    return Team(
        members=[_member(m, user, chats.get(m.id, 0)) for m, user in members],
        invites=[_invite(invite) for invite in invites],
        seats=Seats(used=used, limit=limit),
    )


async def get_member_names(session: AsyncSession, access: Access) -> MemberNames:
    rows = await session.execute(
        select(Membership.id, User.name)
        .join(User)
        .where(Membership.workspace_id == access.workspace.id, Membership.status == "active")
        .order_by(User.name)
    )
    return MemberNames(items=[MemberName(id=id, name=name) for id, name in rows])


async def _find_member(
    session: AsyncSession, access: Access, member_id: UUID
) -> tuple[Membership, User]:
    row = (
        await session.execute(
            select(Membership, User)
            .join(User)
            .where(Membership.id == member_id, Membership.workspace_id == access.workspace.id)
        )
    ).one_or_none()
    if row is None:
        raise not_found()
    return row


def _owner_protected(message: str) -> ApiError:
    return ApiError(409, "owner_protected", message)


async def change_permissions(
    session: AsyncSession, access: Access, member_id: UUID, permissions: list[Permission]
) -> MemberOut:
    membership, user = await _find_member(session, access, member_id)
    if membership.role == "owner":
        raise _owner_protected("The admin always has every permission.")
    membership.permissions = permissions
    await session.commit()
    chats = await count_assigned(session, access.workspace.id)
    return _member(membership, user, chats.get(membership.id, 0))


async def remove_member(session: AsyncSession, access: Access, member_id: UUID) -> None:
    membership, _ = await _find_member(session, access, member_id)
    if membership.role == "owner":
        raise _owner_protected("The admin can't be removed.")
    membership.status = "removed"
    membership.removed_at = datetime.now(UTC)
    chats = await unassign_all(session, membership.id)
    await session.commit()
    for chat in chats:
        announce(chat, "conversation.updated")


async def restore_member(session: AsyncSession, access: Access, member_id: UUID) -> MemberOut:
    membership, user = await _find_member(session, access, member_id)
    if membership.status == "removed":
        await require_limit(session, access.workspace.id, "members")
        membership.status = "active"
        membership.removed_at = None
    await session.commit()
    chats = await count_assigned(session, access.workspace.id)
    return _member(membership, user, chats.get(membership.id, 0))


async def _send(session: AsyncSession, invite: Invite) -> InviteOut:
    """A new link for 7 days. The old one stops now; the job makes the new one."""
    invite.token_hash = token_hash(new_token())
    invite.expires_at = datetime.now(UTC) + timedelta(days=get_settings().invite_days)
    invite.email_failed = False
    session.add(invite)
    await session.flush()
    await enqueue(session, "email.send_invite", invite_id=str(invite.id))
    await session.commit()
    return _invite(invite)


async def invite(session: AsyncSession, access: Access, new: NewInvite) -> InviteOut:
    workspace_id = access.workspace.id
    email = new.email.lower()
    member = (
        await session.execute(
            select(Membership, User)
            .join(User)
            .where(Membership.workspace_id == workspace_id, User.email == email)
        )
    ).one_or_none()
    if member:
        membership, user = member
        if membership.status == "active":
            raise ApiError(409, "already_member", f"{user.name} is already in your team.")
        raise ApiError(
            409,
            "member_removed",
            f"{user.name} was removed from your team. Restore {user.name} instead.",
            member_id=str(membership.id),
        )
    # Locks the business: two invites at once can't take the last seat or the same email.
    await session.execute(
        select(Workspace.id).where(Workspace.id == workspace_id).with_for_update(key_share=True)
    )
    permissions = STANDARD_PERMISSIONS if new.permissions is None else new.permissions
    waiting = await session.scalar(
        select(Invite).where(
            Invite.workspace_id == workspace_id, Invite.email == email, Invite.status == "pending"
        )
    )
    if waiting:
        if new.permissions is not None:
            waiting.permissions = permissions
        return await _send_again(session, waiting)
    await require_limit(session, workspace_id, "members")
    return await _send(
        session,
        Invite(
            workspace_id=workspace_id,
            email=email,
            permissions=permissions,
            invited_by=access.user.id,
        ),
    )


async def _send_again(session: AsyncSession, invite: Invite) -> InviteOut:
    if invite.expires_at <= datetime.now(UTC):  # it gave its seat back
        await require_limit(session, invite.workspace_id, "members")
    return await _send(session, invite)


async def _find_invite(session: AsyncSession, access: Access, invite_id: UUID) -> Invite:
    invite = await session.scalar(
        select(Invite).where(
            Invite.id == invite_id,
            Invite.workspace_id == access.workspace.id,
            Invite.status == "pending",
        )
    )
    if invite is None:
        raise not_found()
    return invite


async def resend_invite(session: AsyncSession, access: Access, invite_id: UUID) -> InviteOut:
    return await _send_again(session, await _find_invite(session, access, invite_id))


async def cancel_invite(session: AsyncSession, access: Access, invite_id: UUID) -> None:
    (await _find_invite(session, access, invite_id)).status = "cancelled"
    await session.commit()


async def _open_link(
    session: AsyncSession, token: str, *, lock: bool = False
) -> tuple[Invite, Workspace]:
    query = (
        select(Invite, Workspace)
        .join(Workspace)
        .where(
            Invite.token_hash == token_hash(token),
            Invite.status == "pending",
            Invite.expires_at > func.now(),
        )
    )
    if lock:
        query = query.with_for_update(of=Invite)
    row = (await session.execute(query)).one_or_none()
    if row is None:
        raise ApiError(
            410,
            "invite_invalid",
            "This invitation is no longer valid. Ask your admin for a new one.",
        )
    return row


async def preview_invite(session: AsyncSession, token: str) -> InvitePreview:
    invite, workspace = await _open_link(session, token)
    return InvitePreview(workspace_name=workspace.name, email=invite.email)


async def accept_invite(session: AsyncSession, caller: Caller, token: str) -> JoinedWorkspace:
    invite, workspace = await _open_link(session, token, lock=True)
    user = caller.user
    if user.email != invite.email:
        raise ApiError(
            409,
            "email_mismatch",
            f"You're signing in as {user.email}, but this invite is for {invite.email}. "
            f"Sign in with {invite.email}.",
        )
    if not caller.signed_in_with_google:
        # A password account may use an email that isn't theirs; Google proves it.
        raise ApiError(403, "google_required", "Continue with Google to join.")
    session.add(
        Membership(
            workspace_id=workspace.id,
            user_id=user.id,
            role="sales",
            permissions=invite.permissions,
            last_used_at=datetime.now(UTC),
        )
    )
    invite.status = "accepted"
    await session.commit()
    return JoinedWorkspace(id=workspace.id, name=workspace.name, role="sales")

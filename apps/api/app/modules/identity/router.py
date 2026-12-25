from uuid import UUID

from fastapi import APIRouter

from app.core.db import Session
from app.core.schemas import ERRORS
from app.modules.identity import service, team
from app.modules.identity.access import LoggedIn, Member, Owner
from app.modules.identity.schemas import (
    CurrentWorkspace,
    Invite,
    InvitePreview,
    JoinedWorkspace,
    Me,
    MemberNames,
    NewInvite,
    NewWorkspace,
    PermissionsChange,
    Team,
    WorkspaceSettings,
    WorkspaceSettingsChange,
)
from app.modules.identity.schemas import Member as MemberOut

router = APIRouter(prefix="/api/v1", tags=["login and team"], responses=ERRORS)


@router.get("/me")
async def get_me(session: Session, caller: LoggedIn) -> Me:
    return await service.get_me(session, caller.user)


@router.put("/me/current-workspace", status_code=204)
async def set_current_workspace(session: Session, caller: LoggedIn, body: CurrentWorkspace) -> None:
    """Remember the business that opens after the next login."""
    await service.set_current_workspace(session, caller.user, body.workspace_id)


@router.post("/workspaces", status_code=201)
async def create_workspace(
    session: Session, caller: LoggedIn, body: NewWorkspace
) -> JoinedWorkspace:
    return await service.create_workspace(session, caller.user, body)


@router.patch("/workspaces/{wid}")
async def change_workspace(
    session: Session, owner: Owner, body: WorkspaceSettingsChange
) -> WorkspaceSettings:
    return await service.change_workspace(session, owner, body)


@router.get("/workspaces/{wid}/members")
async def get_team(session: Session, owner: Owner) -> Team:
    return await team.get_team(session, owner)


@router.get("/workspaces/{wid}/members/names")
async def get_member_names(session: Session, member: Member) -> MemberNames:
    return await team.get_member_names(session, member)


@router.patch("/workspaces/{wid}/members/{member_id}")
async def change_permissions(
    session: Session, owner: Owner, member_id: UUID, body: PermissionsChange
) -> MemberOut:
    return await team.change_permissions(session, owner, member_id, body.permissions)


@router.delete("/workspaces/{wid}/members/{member_id}", status_code=204)
async def remove_member(session: Session, owner: Owner, member_id: UUID) -> None:
    """Can be undone. The person's chats become unassigned."""
    await team.remove_member(session, owner, member_id)


@router.post("/workspaces/{wid}/members/{member_id}/restore")
async def restore_member(session: Session, owner: Owner, member_id: UUID) -> MemberOut:
    return await team.restore_member(session, owner, member_id)


@router.post("/workspaces/{wid}/invites", status_code=201)
async def invite(session: Session, owner: Owner, body: NewInvite) -> Invite:
    return await team.invite(session, owner, body)


@router.post("/workspaces/{wid}/invites/{invite_id}/resend")
async def resend_invite(session: Session, owner: Owner, invite_id: UUID) -> Invite:
    """A new link for 7 days; the old one stops working."""
    return await team.resend_invite(session, owner, invite_id)


@router.delete("/workspaces/{wid}/invites/{invite_id}", status_code=204)
async def cancel_invite(session: Session, owner: Owner, invite_id: UUID) -> None:
    await team.cancel_invite(session, owner, invite_id)


@router.get("/invites/{token}")
async def preview_invite(session: Session, token: str) -> InvitePreview:
    """Works without login."""
    return await team.preview_invite(session, token)


@router.post("/invites/{token}/accept")
async def accept_invite(session: Session, caller: LoggedIn, token: str) -> JoinedWorkspace:
    return await team.accept_invite(session, caller, token)

from uuid import UUID

from fastapi import APIRouter

from app.core.db import Session
from app.core.schemas import ERRORS
from app.modules.example_ids import WORKSPACE
from app.modules.identity import examples, service
from app.modules.identity.access import LoggedIn, Owner
from app.modules.identity.schemas import (
    CurrentWorkspace,
    Invite,
    InvitePreview,
    JoinedWorkspace,
    Me,
    Member,
    MemberNames,
    NewInvite,
    NewWorkspace,
    PermissionsChange,
    Team,
    WorkspaceSettings,
    WorkspaceSettingsChange,
)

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
async def get_team(wid: UUID) -> Team:
    return examples.TEAM


@router.get("/workspaces/{wid}/members/names")
async def get_member_names(wid: UUID) -> MemberNames:
    return MemberNames(items=examples.NAMES)


@router.patch("/workspaces/{wid}/members/{member_id}")
async def change_permissions(wid: UUID, member_id: UUID, body: PermissionsChange) -> Member:
    return examples.MEMBERS[1].model_copy(update={"permissions": body.permissions})


@router.delete("/workspaces/{wid}/members/{member_id}", status_code=204)
async def remove_member(wid: UUID, member_id: UUID) -> None:
    """Can be undone. The person's chats become unassigned."""


@router.post("/workspaces/{wid}/members/{member_id}/restore")
async def restore_member(wid: UUID, member_id: UUID) -> Member:
    return examples.MEMBERS[2].model_copy(update={"status": "active"})


@router.post("/workspaces/{wid}/invites", status_code=201)
async def invite(wid: UUID, body: NewInvite) -> Invite:
    return examples.INVITES[0].model_copy(update={"email": body.email})


@router.post("/workspaces/{wid}/invites/{invite_id}/resend")
async def resend_invite(wid: UUID, invite_id: UUID) -> Invite:
    """A new link for 7 days; the old one stops working."""
    return examples.INVITES[0]


@router.delete("/workspaces/{wid}/invites/{invite_id}", status_code=204)
async def cancel_invite(wid: UUID, invite_id: UUID) -> None: ...


@router.get("/invites/{token}")
async def preview_invite(token: str) -> InvitePreview:
    """Works without login."""
    return InvitePreview(workspace_name="Al Noor Mobiles", email="sara@example.com")


@router.post("/invites/{token}/accept")
async def accept_invite(token: str) -> JoinedWorkspace:
    return JoinedWorkspace(id=WORKSPACE, name="Al Noor Mobiles", role="sales")

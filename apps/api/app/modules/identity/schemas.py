from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr

from app.core.schemas import Text

Role = Literal["owner", "sales"]
Permission = Literal[
    "chats.view_history",
    "chats.reply",
    "chats.assign_others",
    "contacts.view_phone",
    "contacts.export",
    "campaigns.manage",
    "agent.edit",
    "files.upload",
    "channels.manage",
    "dashboard.view",
    "knowledge.edit",
    "offers.edit",
    "contacts.delete",
]


class NewWorkspace(BaseModel):
    name: Text(100)
    accepted_terms: bool


class JoinedWorkspace(BaseModel):
    id: UUID
    name: str
    role: Role


class Me(BaseModel):
    class User(BaseModel):
        id: UUID
        name: str
        email: str
        email_verified: bool
        is_platform_admin: bool

    class Workspace(BaseModel):
        id: UUID
        name: str
        role: Role
        status: Literal["active", "blocked"]
        timezone: str
        permissions: list[Permission]
        """What this person may do here. The owner has all of them."""
        last_used_at: datetime | None

    user: User
    workspaces: list[Workspace]
    """Last used first."""


class CurrentWorkspace(BaseModel):
    workspace_id: UUID


class WorkspaceSettings(BaseModel):
    id: UUID
    name: str
    timezone: str


class WorkspaceSettingsChange(BaseModel):
    name: Text(100) | None = None
    timezone: str | None = None
    """IANA name, for example `Asia/Dubai`."""


class Member(BaseModel):
    id: UUID
    name: str
    email: str
    role: Role
    status: Literal["active", "removed"]
    last_active_at: datetime | None
    permissions: list[Permission]
    assigned_chats: int


class Invite(BaseModel):
    id: UUID
    email: str
    status: Literal["pending", "accepted", "cancelled"]
    expires_at: datetime
    email_failed: bool


class Seats(BaseModel):
    used: int
    limit: int


class Team(BaseModel):
    members: list[Member]
    invites: list[Invite]
    """Waiting invites only."""
    seats: Seats


class MemberName(BaseModel):
    id: UUID
    name: str


class MemberNames(BaseModel):
    items: list[MemberName]


class NewInvite(BaseModel):
    email: EmailStr
    permissions: list[Permission] | None = None
    """All permissions that are on. Left out = the standard ones."""


class PermissionsChange(BaseModel):
    permissions: list[Permission]
    """All permissions that are on, not only the changed one."""


class InvitePreview(BaseModel):
    workspace_name: str
    email: str

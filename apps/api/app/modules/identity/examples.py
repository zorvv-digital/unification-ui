from datetime import UTC, datetime, timedelta
from typing import get_args

from app.modules.example_ids import AHMED, MARIAM, OMAR, OTHER_WORKSPACE, WORKSPACE, example_id
from app.modules.identity.schemas import Invite, Me, Member, MemberName, Permission, Seats, Team

NOW = datetime.now(UTC).replace(microsecond=0)
ALL: list[Permission] = list(get_args(Permission))
STANDARD: list[Permission] = ["chats.view_history", "chats.reply", "contacts.view_phone"]

ME = Me(
    user=Me.User(
        id=example_id(9, 1),
        name="Omar Haddad",
        email="omar@example.com",
        email_verified=False,
        is_platform_admin=True,
    ),
    workspaces=[
        Me.Workspace(
            id=WORKSPACE,
            name="Al Noor Mobiles",
            role="owner",
            status="active",
            timezone="Asia/Dubai",
            permissions=ALL,
            last_used_at=NOW,
        ),
        Me.Workspace(
            id=OTHER_WORKSPACE,
            name="Test Perfumes",
            role="sales",
            status="active",
            timezone="Asia/Dubai",
            permissions=STANDARD,
            last_used_at=NOW - timedelta(days=3),
        ),
    ],
)
MEMBERS = [
    Member(
        id=OMAR,
        name="Omar Haddad",
        email="omar@example.com",
        role="owner",
        status="active",
        last_active_at=NOW,
        permissions=ALL,
        assigned_chats=0,
    ),
    Member(
        id=MARIAM,
        name="Mariam Saleh",
        email="mariam@example.com",
        role="sales",
        status="active",
        last_active_at=NOW - timedelta(minutes=20),
        permissions=[*STANDARD, "contacts.export"],
        assigned_chats=12,
    ),
    Member(
        id=AHMED,
        name="Ahmed Ali",
        email="ahmed@example.com",
        role="sales",
        status="removed",
        last_active_at=NOW - timedelta(days=9),
        permissions=STANDARD,
        assigned_chats=0,
    ),
]
INVITES = [
    Invite(
        id=example_id(10, 1),
        email="sara@example.com",
        status="pending",
        expires_at=NOW + timedelta(days=7),
        email_failed=False,
    ),
    Invite(
        id=example_id(10, 2),
        email="ali@example.com",
        status="pending",
        expires_at=NOW + timedelta(days=5),
        email_failed=True,
    ),
]
TEAM = Team(members=MEMBERS, invites=INVITES, seats=Seats(used=4, limit=20))
NAMES = [MemberName(id=m.id, name=m.name) for m in MEMBERS if m.status == "active"]

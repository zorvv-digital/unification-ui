from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.models import CreatedAt, Id, Time, WorkspaceId


class User(Base):
    __tablename__ = "users"

    # The same id as in the login service.
    id: Mapped[UUID] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    email_verified_at: Mapped[Time | None]
    terms_accepted_at: Mapped[Time | None]
    # One of us. Set only by `python -m app.cli make-platform-admin`.
    is_platform_admin: Mapped[bool] = mapped_column(default=False, server_default=text("false"))


class Workspace(Base):
    __tablename__ = "workspaces"
    __table_args__ = (
        CheckConstraint("char_length(name) BETWEEN 1 AND 100", name="name"),
        CheckConstraint("status IN ('active', 'blocked')", name="status"),
    )

    id: Mapped[Id]
    name: Mapped[str]
    timezone: Mapped[str] = mapped_column(server_default="Asia/Dubai", default="Asia/Dubai")
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[CreatedAt]
    # The database fills in the default plan, so nothing can create a business without one.
    plan_id: Mapped[UUID] = mapped_column(
        ForeignKey("plans.id"), server_default=text("default_plan_id()")
    )
    auto_tagging: Mapped[bool] = mapped_column(default=True, server_default=text("true"))
    """The AI adds tags to contacts, also while its replies are off."""
    status: Mapped[str] = mapped_column(default="active", server_default="active")
    blocked_at: Mapped[Time | None]
    blocked_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))


class Membership(Base):
    __tablename__ = "memberships"
    __table_args__ = (
        UniqueConstraint("workspace_id", "user_id"),
        Index(
            "uq_memberships_one_owner",
            "workspace_id",
            unique=True,
            postgresql_where=text("role = 'owner'"),
        ),
        CheckConstraint("role IN ('owner', 'sales')", name="role"),
        CheckConstraint("status IN ('active', 'removed')", name="status"),
    )

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    role: Mapped[str]
    permissions: Mapped[list[str]] = mapped_column(JSONB, default=list)
    status: Mapped[str] = mapped_column(default="active", server_default="active")
    joined_at: Mapped[CreatedAt]
    last_used_at: Mapped[Time | None]
    last_active_at: Mapped[Time | None]
    removed_at: Mapped[Time | None]


class Invite(Base):
    __tablename__ = "invites"
    __table_args__ = (
        Index(
            "uq_invites_one_pending",
            "workspace_id",
            "email",
            unique=True,
            postgresql_where=text("status = 'pending'"),
        ),
        CheckConstraint("status IN ('pending', 'accepted', 'cancelled')", name="status"),
    )

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    email: Mapped[str]
    permissions: Mapped[list[str]] = mapped_column(JSONB)
    token_hash: Mapped[str] = mapped_column(unique=True)
    status: Mapped[str] = mapped_column(default="pending", server_default="pending")
    email_failed: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    invited_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[Time]
    created_at: Mapped[CreatedAt]

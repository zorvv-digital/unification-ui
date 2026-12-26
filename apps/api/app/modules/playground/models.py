from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.models import CreatedAt, Id, Time


class AgentVersion(Base):
    """The sections of the agent after one change. `agents.current_version_id` is the live one."""

    __tablename__ = "agent_versions"
    __table_args__ = (UniqueConstraint("workspace_id", "number"),)

    id: Mapped[Id]
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"))
    number: Mapped[int]
    sections: Mapped[dict[str, str]] = mapped_column(JSONB)
    summary: Mapped[str]
    """What changed, for people."""
    saved: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    """Never deleted by itself."""
    name: Mapped[str | None]
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[CreatedAt] = mapped_column(index=True)


class PlaygroundMessage(Base):
    """Everyone has their own chat with the agent. No customer ever sees it."""

    __tablename__ = "playground_messages"
    __table_args__ = (
        CheckConstraint("role IN ('customer', 'agent', 'report', 'builder')", name="role"),
        Index("ix_playground_messages_chat", "workspace_id", "user_id", "created_at"),
    )

    id: Mapped[Id]
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    role: Mapped[str]
    """`customer`: the person, who plays one. `report`: what they didn't like. `builder`: what
    changed after it."""
    content: Mapped[dict] = mapped_column(JSONB)
    version_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("agent_versions.id", ondelete="SET NULL"), index=True
    )
    """The version that answered, or that the builder made."""
    created_at: Mapped[Time]

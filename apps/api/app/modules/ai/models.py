from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.models import CreatedAt, Id, Time, WorkspaceId


class Agent(Base):
    """The AI salesperson of a business: one each."""

    __tablename__ = "agents"

    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), primary_key=True
    )
    name: Mapped[str]
    sections: Mapped[dict[str, str]] = mapped_column(JSONB)
    """The parts of the prompt that the business may change. The locked rules are in the code."""
    current_version_id: Mapped[UUID] = mapped_column(ForeignKey("agent_versions.id"))
    """Holds the same sections. Changed only by `playground/versions.py`."""
    updated_at: Mapped[Time] = mapped_column(server_default=func.now(), onupdate=func.now())


class LlmSettings(Base):
    """Which model a business uses. The row without a business is for everyone else."""

    __tablename__ = "llm_settings"
    __table_args__ = (
        Index(
            "uq_llm_settings_workspace",
            "workspace_id",
            unique=True,
            postgresql_nulls_not_distinct=True,
        ),
    )

    id: Mapped[Id]
    workspace_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE")
    )
    provider: Mapped[str]
    model: Mapped[str]
    params: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'"))
    api_key_encrypted: Mapped[bytes | None]


class AiSettings(Base):
    """Settings -> AI controls. No row = the business changed nothing yet (`controls.defaults`)."""

    __tablename__ = "ai_settings"
    __table_args__ = (
        CheckConstraint("delay_min_s >= 0 AND delay_max_s >= delay_min_s", name="delay"),
        CheckConstraint("human_first_s >= 0", name="human_first"),
    )

    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), primary_key=True
    )
    enabled: Mapped[bool]
    delay_min_s: Mapped[int]
    delay_max_s: Mapped[int]
    human_first_s: Mapped[int]
    hours_enabled: Mapped[bool]
    hours: Mapped[list[dict]] = mapped_column(JSONB)
    away_text: Mapped[str]
    away_says_ai: Mapped[bool]
    retry_per_minute: Mapped[int | None]
    """Empty = the number in the config."""


class AiPlatformSwitch(Base):
    """No row = on."""

    __tablename__ = "ai_platform_switches"
    __table_args__ = (
        CheckConstraint("platform IN ('whatsapp', 'instagram', 'messenger')", name="platform"),
    )

    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), primary_key=True
    )
    platform: Mapped[str] = mapped_column(primary_key=True)
    enabled: Mapped[bool]


class Handover(Base):
    """The AI asked for a person. One open at a time per chat."""

    __tablename__ = "handovers"
    __table_args__ = (
        Index(
            "uq_handovers_one_open",
            "conversation_id",
            unique=True,
            postgresql_where=text("resolved_at IS NULL"),
        ),
        CheckConstraint("char_length(message) BETWEEN 1 AND 300", name="message"),
    )

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    reason: Mapped[str]
    message: Mapped[str]
    created_at: Mapped[CreatedAt]
    resolved_at: Mapped[Time | None]
    resolved_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))


class AiRun(Base):
    """What the AI did about one customer message."""

    __tablename__ = "ai_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('waiting', 'running', 'replied', 'not_replied', 'failed')", name="status"
        ),
        Index("ix_ai_runs_newest", "workspace_id", "created_at"),
    )

    id: Mapped[Id]
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"))
    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    message_id: Mapped[UUID] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"), unique=True
    )
    status: Mapped[str]
    reason: Mapped[str | None]
    provider: Mapped[str | None]
    model: Mapped[str | None]
    tokens_in: Mapped[int | None]
    tokens_out: Mapped[int | None]
    latency_ms: Mapped[int | None]
    created_at: Mapped[CreatedAt]


class AiDebugLog(Base):
    """What the AI read and did. Only for our developers, only when AI_DEBUG_LOG is on."""

    __tablename__ = "ai_debug_log"

    id: Mapped[Id]
    run_id: Mapped[UUID] = mapped_column(ForeignKey("ai_runs.id", ondelete="CASCADE"), index=True)
    payload: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[CreatedAt] = mapped_column(index=True)

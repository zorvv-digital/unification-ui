from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.models import CreatedAt, Id, Time


class Plan(Base):
    __tablename__ = "plans"
    __table_args__ = (
        Index("uq_plans_one_default", "is_default", unique=True, postgresql_where="is_default"),
    )

    id: Mapped[Id]
    key: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    limits: Mapped[dict[str, int]] = mapped_column(JSONB)
    is_default: Mapped[bool] = mapped_column(server_default=text("false"))


class WorkspaceLimit(Base):
    """A limit of one business that differs from its plan."""

    __tablename__ = "workspace_limits"
    __table_args__ = (CheckConstraint("value >= 0", name="value"),)

    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), primary_key=True
    )
    key: Mapped[str] = mapped_column(primary_key=True)
    value: Mapped[int]
    set_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[Time] = mapped_column(server_default=text("now()"))


class UsageEvent(Base):
    __tablename__ = "usage_events"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('ai_reply', 'reply_draft', 'playground', 'classifier')", name="kind"
        ),
        Index("ix_usage_events_count", "workspace_id", "kind", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"))
    kind: Mapped[str]
    model: Mapped[str]
    tokens_in: Mapped[int]
    tokens_out: Mapped[int]
    ref_id: Mapped[UUID | None]
    idempotency_key: Mapped[str] = mapped_column(unique=True)
    created_at: Mapped[CreatedAt]

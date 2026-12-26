from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.models import CreatedAt, Id, Time, WorkspaceId


class ChannelAccount(Base):
    """A WhatsApp number, Instagram account or Facebook Page that a business connected."""

    __tablename__ = "channel_accounts"
    __table_args__ = (
        CheckConstraint("type IN ('whatsapp', 'instagram', 'messenger')", name="type"),
        CheckConstraint("status IN ('connected', 'needs_reauth', 'disconnected')", name="status"),
        CheckConstraint(
            "history_import_status IN"
            " ('none', 'pending', 'running', 'done', 'not_shared', 'failed')",
            name="history_import_status",
        ),
        # One account can't be connected to two businesses.
        Index(
            "uq_channel_accounts_external",
            "type",
            "external_id",
            unique=True,
            postgresql_where="status <> 'disconnected'",
        ),
    )

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    type: Mapped[str]
    external_id: Mapped[str]
    display_name: Mapped[str]
    handle: Mapped[str | None]
    waba_id: Mapped[str | None]
    business_id: Mapped[str | None]
    meta_person_id: Mapped[str | None]
    """Instagram, Messenger: who allowed it. Meta names only them when they take it back."""
    token_encrypted: Mapped[bytes | None]
    token_expires_at: Mapped[Time | None]
    pin_encrypted: Mapped[bytes | None]
    status: Mapped[str] = mapped_column(server_default="connected")
    lost_reason: Mapped[str | None]
    lost_at: Mapped[Time | None]
    coexistence: Mapped[bool] = mapped_column(server_default=text("false"))
    history_import_status: Mapped[str] = mapped_column(server_default="none")
    quality_rating: Mapped[str | None]
    messaging_limit_tier: Mapped[str | None]
    connected_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    connected_at: Mapped[Time] = mapped_column(server_default=func.now())
    disconnected_at: Mapped[Time | None]
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[Time] = mapped_column(server_default=func.now(), onupdate=func.now())


class MetaConnectSession(Base):
    """While someone connects Instagram or picks a Page. Lives 10 minutes."""

    __tablename__ = "meta_connect_sessions"
    __table_args__ = (CheckConstraint("kind IN ('instagram', 'messenger')", name="kind"),)

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    kind: Mapped[str]
    state: Mapped[str] = mapped_column(unique=True)
    payload_encrypted: Mapped[bytes | None]
    expires_at: Mapped[Time]
    created_at: Mapped[CreatedAt]


class WebhookEvent(Base):
    """What a platform sent us, as it came. No business: one event may hold several."""

    __tablename__ = "webhook_events"
    __table_args__ = (
        Index("ix_webhook_events_waiting", "processed_at", postgresql_where="processed_at IS NULL"),
    )

    id: Mapped[Id]
    object: Mapped[str]
    body_sha256: Mapped[str] = mapped_column(unique=True)
    payload: Mapped[dict] = mapped_column(JSONB)
    received_at: Mapped[Time] = mapped_column(server_default=func.now())
    processed_at: Mapped[Time | None]
    attempts: Mapped[int] = mapped_column(server_default=text("0"))
    error: Mapped[str | None]

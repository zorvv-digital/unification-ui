from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.models import CreatedAt, Id, Time, WorkspaceId


class Conversation(Base):
    """T1: one chat per contact and connected account. It is never closed."""

    __tablename__ = "conversations"
    __table_args__ = (
        UniqueConstraint("channel_account_id", "contact_id"),
        Index("ix_conversations_newest", "workspace_id", "last_message_at", "id"),
    )

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    channel_account_id: Mapped[UUID] = mapped_column(ForeignKey("channel_accounts.id"))
    contact_id: Mapped[UUID] = mapped_column(ForeignKey("contacts.id"), index=True)
    channel: Mapped[str]
    assigned_to: Mapped[UUID | None] = mapped_column(ForeignKey("memberships.id"), index=True)
    assigned_at: Mapped[Time | None]
    last_message_at: Mapped[Time]
    last_message_preview: Mapped[str] = mapped_column(server_default="")
    last_message_direction: Mapped[str] = mapped_column(server_default="in")
    last_inbound_at: Mapped[Time | None]
    waiting_since: Mapped[Time | None]
    last_typing_at: Mapped[Time | None]
    """When a person of the team last typed. The AI waits for them."""
    last_typing_by: Mapped[UUID | None] = mapped_column(ForeignKey("memberships.id"))
    ai_enabled: Mapped[bool] = mapped_column(server_default=text("true"), default=True)
    """Only this chat's own switch. Whether the AI replies: `app.modules.ai.state`."""
    ai_reason: Mapped[str | None]
    """Why the AI didn't answer the newest customer message, or what it waits for."""
    ai_reason_detail: Mapped[dict | None] = mapped_column(JSONB)
    ai_failed_at: Mapped[Time | None]
    away_sent_at: Mapped[Time | None]
    converted_at: Mapped[Time | None]
    converted_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[CreatedAt]
    """When the first message was sent, so an imported old chat counts as old."""


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint("direction IN ('in', 'out', 'note')", name="direction"),
        CheckConstraint(
            "sender_type IN ('customer', 'person', 'ai', 'campaign', 'phone_app', 'system')",
            name="sender_type",
        ),
        CheckConstraint(
            "type IN ('text', 'image', 'video', 'audio', 'document', 'sticker', 'location',"
            " 'reaction', 'template', 'unsupported')",
            name="type",
        ),
        CheckConstraint(
            "status IN ('received', 'queued', 'sent', 'delivered', 'read', 'failed')",
            name="status",
        ),
        # The same delivery twice, or a double click, never makes a second message.
        UniqueConstraint("channel_account_id", "external_id"),
        UniqueConstraint("conversation_id", "client_id"),
        Index("ix_messages_newest", "conversation_id", "sent_at", "id"),
        Index(
            "ix_messages_search",
            "text",
            postgresql_using="gin",
            postgresql_ops={"text": "gin_trgm_ops"},
        ),
    )

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    conversation_id: Mapped[UUID] = mapped_column(ForeignKey("conversations.id"))
    channel_account_id: Mapped[UUID] = mapped_column(ForeignKey("channel_accounts.id"))
    direction: Mapped[str]
    sender_type: Mapped[str]
    sender_id: Mapped[UUID | None] = mapped_column(ForeignKey("memberships.id"))
    type: Mapped[str]
    text: Mapped[str | None]
    payload: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'"))
    """`location`, `media_ref`, `deleted`; `waited_since`: to restore if the reply fails.
    `history`: imported; `media_follows`: its file comes later; `other_ids`: it left in parts."""
    external_id: Mapped[str | None]
    reply_to_id: Mapped[UUID | None] = mapped_column(ForeignKey("messages.id"))
    status: Mapped[str]
    error_code: Mapped[str | None]
    client_id: Mapped[str | None]
    human_agent: Mapped[bool] = mapped_column(server_default=text("false"))
    sent_at: Mapped[Time]
    created_at: Mapped[CreatedAt]


class Attachment(Base):
    """A file of a message. Without a message: uploaded by a person and not sent yet."""

    __tablename__ = "attachments"
    __table_args__ = (CheckConstraint("status IN ('pending', 'stored', 'failed')", name="status"),)

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    message_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"), unique=True
    )
    uploaded_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    mime: Mapped[str]
    size_bytes: Mapped[int] = mapped_column(server_default=text("0"))
    filename: Mapped[str | None]
    storage_key: Mapped[str | None]
    status: Mapped[str] = mapped_column(server_default="pending")
    created_at: Mapped[CreatedAt]


class ConversationRead(Base):
    __tablename__ = "conversation_reads"

    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    last_read_at: Mapped[Time]


class QuickReply(Base):
    __tablename__ = "quick_replies"

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    title: Mapped[str]
    body: Mapped[str]
    created_at: Mapped[CreatedAt]

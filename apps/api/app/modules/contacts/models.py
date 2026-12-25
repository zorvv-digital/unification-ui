from datetime import date
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ColumnElement,
    ForeignKey,
    Index,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.models import CreatedAt, Id, Time, WorkspaceId


class Contact(Base):
    """One person on one channel. Our id is the key: WhatsApp may hide the phone."""

    __tablename__ = "contacts"
    __table_args__ = (
        CheckConstraint("channel IN ('whatsapp', 'instagram', 'messenger')", name="channel"),
        CheckConstraint("source IN ('inbound', 'manual', 'phonebook')", name="source"),
        # NULLs don't count as equal, so a missing id never collides.
        UniqueConstraint("workspace_id", "bsuid"),
        UniqueConstraint("workspace_id", "wa_id"),
        UniqueConstraint("channel_account_id", "external_id"),
        Index("ix_contacts_newest", "workspace_id", text("coalesce(last_message_at, created_at)")),
        Index("ix_contacts_phone", "workspace_id", "phone_e164"),
        Index(
            "ix_contacts_search",
            "name",
            "profile_name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops", "profile_name": "gin_trgm_ops"},
        ),
    )

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    channel: Mapped[str]
    # Instagram and Messenger: ids differ per connected account. WhatsApp: empty.
    channel_account_id: Mapped[UUID | None] = mapped_column(ForeignKey("channel_accounts.id"))
    external_id: Mapped[str | None]
    bsuid: Mapped[str | None]
    wa_id: Mapped[str | None]
    phone_e164: Mapped[str | None]
    username: Mapped[str | None]
    name: Mapped[str | None]
    """Given by the team."""
    profile_name: Mapped[str | None]
    """Given by the platform."""
    avatar_url: Mapped[str | None]
    birthday: Mapped[date | None]
    fields: Mapped[dict[str, str]] = mapped_column(JSONB, server_default=text("'{}'"))
    agreed_to_offers: Mapped[bool] = mapped_column(server_default=text("false"))
    source: Mapped[str]
    first_inbound_at: Mapped[Time | None]
    last_message_at: Mapped[Time | None]
    hidden_at: Mapped[Time | None]
    hidden_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[CreatedAt]

    @hybrid_property
    def newest_at(self):
        return self.last_message_at or self.created_at

    @newest_at.inplace.expression
    @classmethod
    def _newest_at(cls) -> ColumnElement:
        return func.coalesce(cls.last_message_at, cls.created_at)


class ContactField(Base):
    __tablename__ = "contact_fields"
    __table_args__ = (
        Index("uq_contact_fields_label", "workspace_id", text("lower(label)"), unique=True),
    )

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    label: Mapped[str]
    position: Mapped[int]
    created_at: Mapped[CreatedAt]


class ContactConsentEvent(Base):
    """Proof of who agreed and when, if Meta asks."""

    __tablename__ = "contact_consent_events"
    __table_args__ = (
        CheckConstraint("source IN ('person', 'new_contact', 'stop')", name="source"),
    )

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    contact_id: Mapped[UUID] = mapped_column(
        ForeignKey("contacts.id", ondelete="CASCADE"), index=True
    )
    agreed: Mapped[bool]
    source: Mapped[str]
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[CreatedAt]

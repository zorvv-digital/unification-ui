from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.models import CreatedAt, Id, WorkspaceId


class Tag(Base):
    """What a customer wants: "Phones", "iPhone 16"."""

    __tablename__ = "tags"
    __table_args__ = (Index("uq_tags_name", "workspace_id", text("lower(name)"), unique=True),)

    id: Mapped[Id]
    workspace_id: Mapped[WorkspaceId]
    name: Mapped[str]
    description: Mapped[str]
    """The AI decides from it who gets the tag."""
    color: Mapped[str]
    created_at: Mapped[CreatedAt]


class ContactTag(Base):
    __tablename__ = "contact_tags"
    __table_args__ = (CheckConstraint("source IN ('ai', 'person')", name="source"),)

    contact_id: Mapped[UUID] = mapped_column(
        ForeignKey("contacts.id", ondelete="CASCADE"), primary_key=True
    )
    tag_id: Mapped[UUID] = mapped_column(
        ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    workspace_id: Mapped[WorkspaceId]
    source: Mapped[str]
    added_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    """Empty for the AI."""
    created_at: Mapped[CreatedAt]


class ContactTagBlock(Base):
    """A person took this tag off this contact: the AI must not add it again."""

    __tablename__ = "contact_tag_blocks"

    contact_id: Mapped[UUID] = mapped_column(
        ForeignKey("contacts.id", ondelete="CASCADE"), primary_key=True
    )
    tag_id: Mapped[UUID] = mapped_column(
        ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    workspace_id: Mapped[WorkspaceId]
    created_at: Mapped[CreatedAt]

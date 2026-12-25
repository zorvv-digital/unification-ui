"""Contacts, custom fields, consent."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0007_contacts"
down_revision: str | None = "0006_knowledge"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "contact_fields",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("label", sa.String(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_contact_fields_workspace_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_contact_fields")),
    )
    op.create_index(
        op.f("ix_contact_fields_workspace_id"), "contact_fields", ["workspace_id"], unique=False
    )
    op.create_index(
        "uq_contact_fields_label",
        "contact_fields",
        ["workspace_id", sa.literal_column("lower(label)")],
        unique=True,
    )
    op.create_table(
        "contacts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("channel", sa.String(), nullable=False),
        sa.Column("channel_account_id", sa.Uuid(), nullable=True),
        sa.Column("external_id", sa.String(), nullable=True),
        sa.Column("bsuid", sa.String(), nullable=True),
        sa.Column("wa_id", sa.String(), nullable=True),
        sa.Column("phone_e164", sa.String(), nullable=True),
        sa.Column("username", sa.String(), nullable=True),
        sa.Column("name", sa.String(), nullable=True),
        sa.Column("profile_name", sa.String(), nullable=True),
        sa.Column("avatar_url", sa.String(), nullable=True),
        sa.Column("birthday", sa.Date(), nullable=True),
        sa.Column(
            "fields",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
        sa.Column(
            "agreed_to_offers", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("first_inbound_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_message_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("hidden_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("hidden_by", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "channel IN ('whatsapp', 'instagram', 'messenger')", name=op.f("ck_contacts_channel")
        ),
        sa.CheckConstraint(
            "source IN ('inbound', 'manual', 'phonebook')", name=op.f("ck_contacts_source")
        ),
        sa.ForeignKeyConstraint(
            ["channel_account_id"],
            ["channel_accounts.id"],
            name=op.f("fk_contacts_channel_account_id"),
        ),
        sa.ForeignKeyConstraint(["hidden_by"], ["users.id"], name=op.f("fk_contacts_hidden_by")),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_contacts_workspace_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_contacts")),
        sa.UniqueConstraint(
            "channel_account_id",
            "external_id",
            name=op.f("uq_contacts_channel_account_id_external_id"),
        ),
        sa.UniqueConstraint("workspace_id", "bsuid", name=op.f("uq_contacts_workspace_id_bsuid")),
        sa.UniqueConstraint("workspace_id", "wa_id", name=op.f("uq_contacts_workspace_id_wa_id")),
    )
    op.create_index(
        "ix_contacts_newest",
        "contacts",
        ["workspace_id", sa.literal_column("coalesce(last_message_at, created_at)")],
        unique=False,
    )
    op.create_index("ix_contacts_phone", "contacts", ["workspace_id", "phone_e164"], unique=False)
    op.create_index(
        "ix_contacts_search",
        "contacts",
        ["name", "profile_name"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"name": "gin_trgm_ops", "profile_name": "gin_trgm_ops"},
    )
    op.create_index(op.f("ix_contacts_workspace_id"), "contacts", ["workspace_id"], unique=False)
    op.create_table(
        "contact_consent_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("contact_id", sa.Uuid(), nullable=False),
        sa.Column("agreed", sa.Boolean(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "source IN ('person', 'new_contact', 'stop')",
            name=op.f("ck_contact_consent_events_source"),
        ),
        sa.ForeignKeyConstraint(
            ["contact_id"],
            ["contacts.id"],
            name=op.f("fk_contact_consent_events_contact_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_contact_consent_events_user_id")
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_contact_consent_events_workspace_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_contact_consent_events")),
    )
    op.create_index(
        op.f("ix_contact_consent_events_contact_id"),
        "contact_consent_events",
        ["contact_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_contact_consent_events_workspace_id"),
        "contact_consent_events",
        ["workspace_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("contact_consent_events")
    op.drop_table("contacts")
    op.drop_table("contact_fields")

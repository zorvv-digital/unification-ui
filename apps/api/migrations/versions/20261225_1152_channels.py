"""Connected channels and stored webhooks."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005_channels"
down_revision: str | None = "0004_plans"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "webhook_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("object", sa.String(), nullable=False),
        sa.Column("body_sha256", sa.String(), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "received_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("attempts", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("error", sa.String(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_webhook_events")),
        sa.UniqueConstraint("body_sha256", name=op.f("uq_webhook_events_body_sha256")),
    )
    op.create_index(
        "ix_webhook_events_waiting",
        "webhook_events",
        ["processed_at"],
        unique=False,
        postgresql_where="processed_at IS NULL",
    )
    op.create_table(
        "channel_accounts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("type", sa.String(), nullable=False),
        sa.Column("external_id", sa.String(), nullable=False),
        sa.Column("display_name", sa.String(), nullable=False),
        sa.Column("handle", sa.String(), nullable=True),
        sa.Column("waba_id", sa.String(), nullable=True),
        sa.Column("business_id", sa.String(), nullable=True),
        sa.Column("token_encrypted", sa.LargeBinary(), nullable=True),
        sa.Column("token_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("pin_encrypted", sa.LargeBinary(), nullable=True),
        sa.Column("status", sa.String(), server_default="connected", nullable=False),
        sa.Column("lost_reason", sa.String(), nullable=True),
        sa.Column("lost_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("coexistence", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("history_import_status", sa.String(), server_default="none", nullable=False),
        sa.Column("quality_rating", sa.String(), nullable=True),
        sa.Column("messaging_limit_tier", sa.String(), nullable=True),
        sa.Column("connected_by", sa.Uuid(), nullable=True),
        sa.Column(
            "connected_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("disconnected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "history_import_status IN ('none', 'pending', 'running', 'done', 'not_shared', 'failed')",
            name=op.f("ck_channel_accounts_history_import_status"),
        ),
        sa.CheckConstraint(
            "status IN ('connected', 'needs_reauth', 'disconnected')",
            name=op.f("ck_channel_accounts_status"),
        ),
        sa.CheckConstraint(
            "type IN ('whatsapp', 'instagram', 'messenger')", name=op.f("ck_channel_accounts_type")
        ),
        sa.ForeignKeyConstraint(
            ["connected_by"], ["users.id"], name=op.f("fk_channel_accounts_connected_by")
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_channel_accounts_workspace_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_channel_accounts")),
    )
    op.create_index(
        op.f("ix_channel_accounts_workspace_id"), "channel_accounts", ["workspace_id"], unique=False
    )
    op.create_index(
        "uq_channel_accounts_external",
        "channel_accounts",
        ["type", "external_id"],
        unique=True,
        postgresql_where="status <> 'disconnected'",
    )
    op.create_table(
        "meta_connect_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("payload_encrypted", sa.LargeBinary(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "kind IN ('instagram', 'messenger')", name=op.f("ck_meta_connect_sessions_kind")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_meta_connect_sessions_user_id")
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_meta_connect_sessions_workspace_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_meta_connect_sessions")),
        sa.UniqueConstraint("state", name=op.f("uq_meta_connect_sessions_state")),
    )
    op.create_index(
        op.f("ix_meta_connect_sessions_workspace_id"),
        "meta_connect_sessions",
        ["workspace_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_meta_connect_sessions_workspace_id"), table_name="meta_connect_sessions")
    op.drop_table("meta_connect_sessions")
    op.drop_index(
        "uq_channel_accounts_external",
        table_name="channel_accounts",
        postgresql_where="status <> 'disconnected'",
    )
    op.drop_index(op.f("ix_channel_accounts_workspace_id"), table_name="channel_accounts")
    op.drop_table("channel_accounts")
    op.drop_index(
        "ix_webhook_events_waiting",
        table_name="webhook_events",
        postgresql_where="processed_at IS NULL",
    )
    op.drop_table("webhook_events")

"""The AI: agent, model, controls, handovers, runs."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0011_ai"
down_revision: str | None = "0010_meta_person"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "agents",
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("sections", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_agents_workspace_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("workspace_id", name=op.f("pk_agents")),
    )
    op.create_table(
        "ai_platform_switches",
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("platform", sa.String(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "platform IN ('whatsapp', 'instagram', 'messenger')",
            name=op.f("ck_ai_platform_switches_platform"),
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_ai_platform_switches_workspace_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("workspace_id", "platform", name=op.f("pk_ai_platform_switches")),
    )
    op.create_table(
        "ai_settings",
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("delay_min_s", sa.Integer(), nullable=False),
        sa.Column("delay_max_s", sa.Integer(), nullable=False),
        sa.Column("human_first_s", sa.Integer(), nullable=False),
        sa.Column("hours_enabled", sa.Boolean(), nullable=False),
        sa.Column("hours", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("away_text", sa.String(), nullable=False),
        sa.Column("away_says_ai", sa.Boolean(), nullable=False),
        sa.Column("retry_per_minute", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "delay_min_s >= 0 AND delay_max_s >= delay_min_s", name=op.f("ck_ai_settings_delay")
        ),
        sa.CheckConstraint("human_first_s >= 0", name=op.f("ck_ai_settings_human_first")),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_ai_settings_workspace_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("workspace_id", name=op.f("pk_ai_settings")),
    )
    op.create_table(
        "llm_settings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=True),
        sa.Column("provider", sa.String(), nullable=False),
        sa.Column("model", sa.String(), nullable=False),
        sa.Column(
            "params",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
        sa.Column("api_key_encrypted", sa.LargeBinary(), nullable=True),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_llm_settings_workspace_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_llm_settings")),
    )
    op.create_index(
        "uq_llm_settings_workspace",
        "llm_settings",
        ["workspace_id"],
        unique=True,
        postgresql_nulls_not_distinct=True,
    )
    op.create_table(
        "handovers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("message", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_by", sa.Uuid(), nullable=True),
        sa.CheckConstraint(
            "char_length(message) BETWEEN 1 AND 300", name=op.f("ck_handovers_message")
        ),
        sa.ForeignKeyConstraint(
            ["conversation_id"],
            ["conversations.id"],
            name=op.f("fk_handovers_conversation_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["resolved_by"], ["users.id"], name=op.f("fk_handovers_resolved_by")
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_handovers_workspace_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_handovers")),
    )
    op.create_index(
        op.f("ix_handovers_conversation_id"), "handovers", ["conversation_id"], unique=False
    )
    op.create_index(op.f("ix_handovers_workspace_id"), "handovers", ["workspace_id"], unique=False)
    op.create_index(
        "uq_handovers_one_open",
        "handovers",
        ["conversation_id"],
        unique=True,
        postgresql_where=sa.text("resolved_at IS NULL"),
    )
    op.create_table(
        "ai_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("message_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("reason", sa.String(), nullable=True),
        sa.Column("provider", sa.String(), nullable=True),
        sa.Column("model", sa.String(), nullable=True),
        sa.Column("tokens_in", sa.Integer(), nullable=True),
        sa.Column("tokens_out", sa.Integer(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('waiting', 'running', 'replied', 'not_replied', 'failed')",
            name=op.f("ck_ai_runs_status"),
        ),
        sa.ForeignKeyConstraint(
            ["conversation_id"],
            ["conversations.id"],
            name=op.f("fk_ai_runs_conversation_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["message_id"], ["messages.id"], name=op.f("fk_ai_runs_message_id"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_ai_runs_workspace_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_runs")),
        sa.UniqueConstraint("message_id", name=op.f("uq_ai_runs_message_id")),
    )
    op.create_index(
        op.f("ix_ai_runs_conversation_id"), "ai_runs", ["conversation_id"], unique=False
    )
    op.create_index("ix_ai_runs_newest", "ai_runs", ["workspace_id", "created_at"], unique=False)
    op.create_table(
        "ai_debug_log",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["run_id"], ["ai_runs.id"], name=op.f("fk_ai_debug_log_run_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_debug_log")),
    )
    op.create_index(
        op.f("ix_ai_debug_log_created_at"), "ai_debug_log", ["created_at"], unique=False
    )
    op.create_index(op.f("ix_ai_debug_log_run_id"), "ai_debug_log", ["run_id"], unique=False)
    op.add_column("conversations", sa.Column("last_typing_by", sa.Uuid(), nullable=True))
    op.add_column(
        "conversations",
        sa.Column("ai_enabled", sa.Boolean(), server_default=sa.text("true"), nullable=False),
    )
    op.add_column("conversations", sa.Column("ai_reason", sa.String(), nullable=True))
    op.add_column(
        "conversations",
        sa.Column("ai_reason_detail", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "conversations", sa.Column("ai_failed_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "conversations", sa.Column("away_sent_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_foreign_key(
        op.f("fk_conversations_last_typing_by"),
        "conversations",
        "memberships",
        ["last_typing_by"],
        ["id"],
    )
    # For every business without its own model. Someone with server access adds the key.
    op.execute(
        "INSERT INTO llm_settings (id, provider, model, params) VALUES"
        " (gen_random_uuid(), 'openai', 'gpt-6.1-terra', '{\"reasoning_effort\": \"low\"}')"
    )


def downgrade() -> None:
    op.drop_constraint(op.f("fk_conversations_last_typing_by"), "conversations", type_="foreignkey")
    op.drop_column("conversations", "away_sent_at")
    op.drop_column("conversations", "ai_failed_at")
    op.drop_column("conversations", "ai_reason_detail")
    op.drop_column("conversations", "ai_reason")
    op.drop_column("conversations", "ai_enabled")
    op.drop_column("conversations", "last_typing_by")
    op.drop_index(op.f("ix_ai_debug_log_run_id"), table_name="ai_debug_log")
    op.drop_index(op.f("ix_ai_debug_log_created_at"), table_name="ai_debug_log")
    op.drop_table("ai_debug_log")
    op.drop_index("ix_ai_runs_newest", table_name="ai_runs")
    op.drop_index(op.f("ix_ai_runs_conversation_id"), table_name="ai_runs")
    op.drop_table("ai_runs")
    op.drop_index(
        "uq_handovers_one_open",
        table_name="handovers",
        postgresql_where=sa.text("resolved_at IS NULL"),
    )
    op.drop_index(op.f("ix_handovers_workspace_id"), table_name="handovers")
    op.drop_index(op.f("ix_handovers_conversation_id"), table_name="handovers")
    op.drop_table("handovers")
    op.drop_index(
        "uq_llm_settings_workspace", table_name="llm_settings", postgresql_nulls_not_distinct=True
    )
    op.drop_table("llm_settings")
    op.drop_table("ai_settings")
    op.drop_table("ai_platform_switches")
    op.drop_table("agents")

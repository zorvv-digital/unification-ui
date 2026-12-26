"""Versions of the agent and the playground chat. Every business gets an agent."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.modules.ai.prompt_texts import BASE_SECTIONS

revision: str = "0012_playground"
down_revision: str | None = "0011_ai"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "agent_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("sections", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("summary", sa.String(), nullable=False),
        sa.Column("saved", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("name", sa.String(), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name=op.f("fk_agent_versions_created_by")
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_agent_versions_workspace_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_agent_versions")),
        sa.UniqueConstraint(
            "workspace_id", "number", name=op.f("uq_agent_versions_workspace_id_number")
        ),
    )
    op.create_index(
        op.f("ix_agent_versions_created_at"), "agent_versions", ["created_at"], unique=False
    )
    op.create_table(
        "playground_messages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("content", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("version_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "role IN ('customer', 'agent', 'report', 'builder')",
            name=op.f("ck_playground_messages_role"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_playground_messages_user_id")
        ),
        sa.ForeignKeyConstraint(
            ["version_id"],
            ["agent_versions.id"],
            name=op.f("fk_playground_messages_version_id"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_playground_messages_workspace_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_playground_messages")),
    )
    op.create_index(
        "ix_playground_messages_chat",
        "playground_messages",
        ["workspace_id", "user_id", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_playground_messages_version_id"),
        "playground_messages",
        ["version_id"],
        unique=False,
    )
    # Every business starts with version 1: its own agent, or our sections like a new business.
    op.get_bind().execute(
        sa.text(
            "INSERT INTO agents (workspace_id, name, sections)"
            " SELECT id, 'Noor', :sections FROM workspaces ON CONFLICT DO NOTHING"
        ).bindparams(sa.bindparam("sections", BASE_SECTIONS, type_=postgresql.JSONB))
    )
    op.execute(
        "INSERT INTO agent_versions (id, workspace_id, number, sections, summary, created_by)"
        " SELECT gen_random_uuid(), w.id, 1, a.sections, 'The first version', w.owner_id"
        " FROM agents a JOIN workspaces w ON w.id = a.workspace_id"
    )
    op.add_column("agents", sa.Column("current_version_id", sa.Uuid(), nullable=True))
    op.execute(
        "UPDATE agents a SET current_version_id = v.id FROM agent_versions v"
        " WHERE v.workspace_id = a.workspace_id"
    )
    op.alter_column("agents", "current_version_id", nullable=False)
    op.create_foreign_key(
        op.f("fk_agents_current_version_id"),
        "agents",
        "agent_versions",
        ["current_version_id"],
        ["id"],
    )


def downgrade() -> None:
    op.drop_constraint(op.f("fk_agents_current_version_id"), "agents", type_="foreignkey")
    op.drop_column("agents", "current_version_id")
    op.drop_index(op.f("ix_playground_messages_version_id"), table_name="playground_messages")
    op.drop_index("ix_playground_messages_chat", table_name="playground_messages")
    op.drop_table("playground_messages")
    op.drop_index(op.f("ix_agent_versions_created_at"), table_name="agent_versions")
    op.drop_table("agent_versions")

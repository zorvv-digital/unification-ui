"""Plans, limits per business, AI usage."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004_plans"
down_revision: str | None = "0003_local_login"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

STANDARD_LIMITS = """{"members": 20, "products": 5000, "files": 200, "instructions": 50,
    "tags": 50, "contact_fields": 10}"""


def upgrade() -> None:
    op.create_table(
        "plans",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("limits", postgresql.JSONB(), nullable=False),
        sa.Column("is_default", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_plans"),
        sa.UniqueConstraint("key", name="uq_plans_key"),
    )
    op.create_index(
        "uq_plans_one_default", "plans", ["is_default"], unique=True, postgresql_where="is_default"
    )
    op.execute(
        f"""
        INSERT INTO plans (key, name, limits, is_default)
        VALUES ('standard', 'Standard', '{STANDARD_LIMITS}', true)
        """.replace(":", "\\:")
    )
    op.execute(
        """
        CREATE FUNCTION default_plan_id() RETURNS uuid LANGUAGE sql STABLE
        AS 'SELECT id FROM plans WHERE is_default'
        """
    )
    op.add_column(
        "workspaces",
        sa.Column(
            "plan_id", sa.Uuid(), server_default=sa.text("default_plan_id()"), nullable=False
        ),
    )
    op.create_foreign_key("fk_workspaces_plan_id", "workspaces", "plans", ["plan_id"], ["id"])
    op.create_table(
        "workspace_limits",
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("value", sa.Integer(), nullable=False),
        sa.Column("set_by", sa.Uuid(), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("value >= 0", name="ck_workspace_limits_value"),
        sa.ForeignKeyConstraint(["set_by"], ["users.id"], name="fk_workspace_limits_set_by"),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name="fk_workspace_limits_workspace_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("workspace_id", "key", name="pk_workspace_limits"),
    )
    op.create_table(
        "usage_events",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("model", sa.String(), nullable=False),
        sa.Column("tokens_in", sa.Integer(), nullable=False),
        sa.Column("tokens_out", sa.Integer(), nullable=False),
        sa.Column("ref_id", sa.Uuid(), nullable=True),
        sa.Column("idempotency_key", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "kind IN ('ai_reply', 'reply_draft', 'playground', 'classifier')",
            name="ck_usage_events_kind",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name="fk_usage_events_workspace_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_usage_events"),
        sa.UniqueConstraint("idempotency_key", name="uq_usage_events_idempotency_key"),
    )
    op.create_index("ix_usage_events_count", "usage_events", ["workspace_id", "kind", "created_at"])


def downgrade() -> None:
    op.drop_table("usage_events")
    op.drop_table("workspace_limits")
    op.drop_column("workspaces", "plan_id")
    op.execute("DROP FUNCTION default_plan_id")
    op.drop_table("plans")

"""Platform admins, blocked businesses."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009_admin"
down_revision: str | None = "0008_inbox"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "is_platform_admin", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
    )
    op.add_column(
        "workspaces", sa.Column("status", sa.String(), server_default="active", nullable=False)
    )
    op.add_column("workspaces", sa.Column("blocked_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("workspaces", sa.Column("blocked_by", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_workspaces_blocked_by"), "workspaces", "users", ["blocked_by"], ["id"]
    )
    op.create_check_constraint(
        op.f("ck_workspaces_status"), "workspaces", "status IN ('active', 'blocked')"
    )


def downgrade() -> None:
    op.drop_constraint(op.f("fk_workspaces_blocked_by"), "workspaces", type_="foreignkey")
    op.drop_column("workspaces", "blocked_by")
    op.drop_column("workspaces", "blocked_at")
    op.drop_column("workspaces", "status")
    op.drop_column("users", "is_platform_admin")

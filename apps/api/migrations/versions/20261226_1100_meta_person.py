"""Who allowed our app on Instagram or Facebook."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010_meta_person"
down_revision: str | None = "0009_admin"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("channel_accounts", sa.Column("meta_person_id", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("channel_accounts", "meta_person_id")

"""Background jobs: Procrastinate's own tables, and the error text of failed jobs."""

from collections.abc import Sequence
from pathlib import Path

from alembic import op

revision: str = "0001_jobs"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# A copy of the installed version's schema. Why not read it from the package: after an upgrade,
# a new database would get the newer schema here and then the upgrade's migration on top of it.
SCHEMA = Path(__file__).parent.parent / "procrastinate_3_12.sql"


def run_script(sql: str) -> None:
    # Straight to psycopg: it accepts several statements at once, and `%` needs no escaping.
    op.get_bind().connection.driver_connection.execute(sql)


def upgrade() -> None:
    run_script(SCHEMA.read_text())
    op.execute(
        """
        CREATE TABLE job_errors (
            job_id bigint PRIMARY KEY REFERENCES procrastinate_jobs (id) ON DELETE CASCADE,
            error text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE job_errors")
    run_script(
        """
        DO $$ DECLARE item record; BEGIN
            FOR item IN SELECT tablename FROM pg_tables
                WHERE schemaname = current_schema() AND tablename LIKE 'procrastinate_%' LOOP
                EXECUTE format('DROP TABLE %I CASCADE', item.tablename);
            END LOOP;
            FOR item IN SELECT oid::regprocedure AS signature FROM pg_proc
                WHERE pronamespace = current_schema()::regnamespace
                AND proname LIKE 'procrastinate_%' LOOP
                EXECUTE format('DROP FUNCTION %s CASCADE', item.signature);
            END LOOP;
            FOR item IN SELECT typname FROM pg_type
                WHERE typnamespace = current_schema()::regnamespace
                AND typname LIKE 'procrastinate_%' AND typtype IN ('e', 'c') LOOP
                EXECUTE format('DROP TYPE IF EXISTS %I CASCADE', item.typname);
            END LOOP;
        END $$
        """
    )

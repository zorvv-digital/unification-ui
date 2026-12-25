from alembic import command
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tests.conftest import alembic_config


async def test_session_runs_a_query(session: AsyncSession) -> None:
    assert await session.scalar(text("SELECT 1")) == 1


def test_migrations_go_down_and_up_again() -> None:
    command.downgrade(alembic_config(), "base")
    command.upgrade(alembic_config(), "head")


def test_exactly_one_migration_head() -> None:
    from alembic.script import ScriptDirectory

    assert len(ScriptDirectory.from_config(alembic_config()).get_heads()) == 1


def test_migrations_and_models_agree() -> None:
    command.check(alembic_config())

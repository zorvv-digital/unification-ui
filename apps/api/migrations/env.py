from alembic import context
from sqlalchemy import create_engine

import app.core.tables  # noqa: F401
from app.core.config import get_settings
from app.core.db import Base


def include_name(name: str | None, type_: str, _parents: dict) -> bool:
    # The job tables have no models; autogenerate must not touch them.
    return not (type_ == "table" and (name or "").startswith(("procrastinate_", "job_errors")))


def run_migrations() -> None:
    engine = create_engine(get_settings().sqlalchemy_url)
    with engine.connect() as connection:
        context.configure(
            connection=connection, target_metadata=Base.metadata, include_name=include_name
        )
        with context.begin_transaction():
            context.run_migrations()


run_migrations()

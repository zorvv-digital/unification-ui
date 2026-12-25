from collections.abc import AsyncIterator

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.db import get_session
from app.main import app

UNREACHABLE = "postgresql+psycopg://secret_user:secret_password@127.0.0.1:1/secret_db"


async def broken_session() -> AsyncIterator[AsyncSession]:
    engine = create_async_engine(UNREACHABLE, connect_args={"connect_timeout": 1})
    async with AsyncSession(engine) as session:
        yield session
    await engine.dispose()


async def test_everything_is_working(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


async def test_database_is_down(client: AsyncClient) -> None:
    app.dependency_overrides[get_session] = broken_session

    response = await client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "database": "unreachable"}


async def test_database_error_is_hidden(client: AsyncClient) -> None:
    app.dependency_overrides[get_session] = broken_session

    response = await client.get("/health")

    assert response.json().keys() == {"status", "database"}
    assert "secret" not in response.text
    assert "127.0.0.1" not in response.text

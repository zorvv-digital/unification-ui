"""Tests run on a real Postgres, in their own database (never on real data)."""

import os
import tempfile

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/unified_test"
)
# Before any `app` import: settings are read once.
os.environ.update(
    ENVIRONMENT="test",
    DATABASE_URL=TEST_DATABASE_URL,
    JOB_POLL_SECONDS="0.1",
    JOB_RETRY_WAIT_SECONDS="0",
    JOB_SHUTDOWN_TIMEOUT_SECONDS="1",
    SSE_HEARTBEAT_SECONDS="0.5",
    LOCAL_STORAGE_FOLDER=tempfile.mkdtemp(prefix="unified_test_files_"),
)

import asyncio  # noqa: E402
from collections.abc import AsyncIterator, Callable, Iterator  # noqa: E402
from contextlib import asynccontextmanager  # noqa: E402
from functools import partial  # noqa: E402
from pathlib import Path  # noqa: E402
from uuid import UUID  # noqa: E402

import httpx  # noqa: E402
import psycopg  # noqa: E402
import pytest  # noqa: E402
import uvicorn  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from psycopg import sql  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from app.adapters import registry  # noqa: E402
from app.adapters.llm.fake import FakeLLM  # noqa: E402
from app.core.db import get_sessionmaker  # noqa: E402
from app.jobs.app import run_workers, stop  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402
from app.modules.ai import handover  # noqa: E402
from app.modules.channels import connection  # noqa: E402
from tests.ai import PlannedAi  # noqa: E402
from tests.fakes import FakeEmail  # noqa: E402
from tests.meta import PretendMeta, use_meta  # noqa: E402
from tests.people import Person, add_member, person  # noqa: E402

API_ROOT = Path(__file__).parent.parent


def alembic_config() -> Config:
    return Config(str(API_ROOT / "alembic.ini"))


@pytest.fixture(scope="session", autouse=True)
def database() -> None:
    """An empty test database with all migrations."""
    server, _, name = TEST_DATABASE_URL.rpartition("/")
    if not name.startswith("unified_test"):
        raise RuntimeError(f"Refusing to empty '{name}': not a test database")
    with psycopg.connect(f"{server}/postgres", autocommit=True) as connection:
        connection.execute(
            sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name))
        )
        connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    command.upgrade(alembic_config(), "head")


@pytest.fixture(autouse=True)
def clean_tables(database: None) -> Iterator[None]:
    yield
    with psycopg.connect(TEST_DATABASE_URL, autocommit=True) as connection:
        tables = connection.execute(
            "SELECT string_agg(quote_ident(tablename), ', ') FROM pg_tables"
            " WHERE schemaname = 'public' AND tablename NOT IN ('alembic_version', 'plans')"
        ).fetchone()[0]
        connection.execute(f"TRUNCATE {tables} RESTART IDENTITY CASCADE")


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    async with get_sessionmaker()() as session:
        yield session


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    """Calls the API in memory, without background jobs."""
    transport = httpx.ASGITransport(fastapi_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    fastapi_app.dependency_overrides.clear()


@asynccontextmanager
async def running_workers() -> AsyncIterator[asyncio.Task[None]]:
    workers = asyncio.create_task(run_workers())
    try:
        yield workers
    finally:
        await stop(workers)


@pytest.fixture
async def workers() -> AsyncIterator[None]:
    async with running_workers():
        yield


@pytest.fixture
async def server() -> AsyncIterator[str]:
    """The API on a real port. Why: the in-memory client can't read an endless stream."""
    config = uvicorn.Config(
        fastapi_app, port=0, lifespan="off", log_level="warning", timeout_graceful_shutdown=1
    )
    server = uvicorn.Server(config)
    task = asyncio.create_task(server.serve())
    while not server.started:
        await asyncio.sleep(0.01)
    port = server.servers[0].sockets[0].getsockname()[1]
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    await task
    fastapi_app.dependency_overrides.clear()


@pytest.fixture
def people(client: httpx.AsyncClient) -> Callable[..., Person]:
    """`omar = people("Omar")`: someone who is logged in."""
    return partial(person, client)


@pytest.fixture
async def emails(monkeypatch: pytest.MonkeyPatch) -> FakeEmail:
    """Collects our emails instead of sending them."""
    fake = FakeEmail()
    monkeypatch.setattr("app.modules.identity.jobs.get_email_sender", lambda: fake)
    monkeypatch.setattr("app.modules.local_login.router.get_email_sender", lambda: fake)
    return fake


@pytest.fixture
def meta(monkeypatch: pytest.MonkeyPatch) -> Iterator[PretendMeta]:
    """Runs the real Meta adapters. `meta.answers` says what Meta answers."""
    yield use_meta(monkeypatch)
    registry.get_channel.cache_clear()
    registry.get_connector.cache_clear()


@pytest.fixture
def ai() -> Iterator[PlannedAi]:
    """The pretend AI: `ai.will("Hello")` plans its next reply."""
    registry.get_agent_runtime.cache_clear()
    yield PlannedAi(registry.get_agent_runtime())
    registry.get_agent_runtime.cache_clear()


@pytest.fixture
def llm() -> Iterator[FakeLLM]:
    """The pretend AI that gives data: plan its `answers`, read what it was `asked`."""
    registry.get_llm.cache_clear()
    yield registry.get_llm()
    registry.get_llm.cache_clear()


@pytest.fixture
def alerts(monkeypatch: pytest.MonkeyPatch) -> list[tuple]:
    """(business, kind, data) of every alert."""
    found: list[tuple] = []

    async def notify(workspace_id: UUID, kind: str, **data: str) -> None:
        found.append((str(workspace_id), kind, data))

    monkeypatch.setattr(connection, "notify", notify)
    monkeypatch.setattr(handover, "notify", notify)
    return found


@pytest.fixture
def omar(people: Callable[..., Person]) -> Person:
    """The admin of business A."""
    return people("Omar")


@pytest.fixture
async def a(omar: Person) -> str:
    return await omar.new_workspace("A")


@pytest.fixture
def bilal(people: Callable[..., Person]) -> Person:
    """The admin of business B."""
    return people("Bilal")


@pytest.fixture
async def b(bilal: Person) -> str:
    return await bilal.new_workspace("B")


@pytest.fixture
async def sara(people: Callable[..., Person], a: str) -> Person:
    """A salesperson of A with the standard permissions."""
    sara = people("Sara")
    await add_member(a, sara)
    return sara

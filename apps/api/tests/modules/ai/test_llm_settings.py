from uuid import UUID, uuid4

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import cli
from app.modules.ai.llm_settings import find_model, set_model
from app.modules.ai.models import Handover, LlmSettings
from app.ports.llm import LlmError
from tests.chats import customer, only_chat
from tests.people import Person


async def set_default(session: AsyncSession, key: str | None = "default-key") -> None:
    await set_model(session, None, provider="openai", model="big", key=key)


async def test_default(session: AsyncSession, a: str) -> None:
    await set_default(session)
    model = await find_model(UUID(a))
    assert (model.provider, model.name, model.key) == ("openai", "big", "default-key")


async def test_override(session: AsyncSession, a: str, b: str) -> None:
    await set_default(session)
    params = {"temperature": 0.2}
    await set_model(
        session, UUID(a), provider="deepinfra", model="deepseek", params=params, key="own-key"
    )
    model = await find_model(UUID(a))
    assert (model.name, model.key, model.params) == ("deepseek", "own-key", params)
    assert (await find_model(UUID(b))).name == "big"


async def test_only_another_model_uses_our_key(session: AsyncSession, a: str) -> None:
    await set_default(session)
    await set_model(session, UUID(a), provider="openai", model="small")
    model = await find_model(UUID(a))
    assert (model.name, model.key) == ("small", "default-key")
    # A key only fits its own provider.
    await set_model(session, UUID(a), provider="gemini", model="flash")
    with pytest.raises(LlmError, match="No key for gemini"):
        await find_model(UUID(a))


async def test_changing_the_provider_forgets_the_old_key(session: AsyncSession, a: str) -> None:
    await set_default(session)
    await set_model(session, None, provider="openai", model="bigger")
    assert (await find_model(UUID(a))).key == "default-key"
    await set_model(session, None, provider="gemini", model="flash")
    with pytest.raises(LlmError, match="No key"):
        await find_model(UUID(a))


async def test_nothing_set(a: str) -> None:
    with pytest.raises(LlmError, match="No AI model"):
        await find_model(UUID(a))


async def test_key_never_returned(session: AsyncSession, a: str, omar: Person) -> None:
    """Encrypted in the database, and not in what a log or an error would print."""
    await set_default(session, "sk-very-secret")
    stored = await session.scalar(select(LlmSettings.api_key_encrypted))
    assert b"very-secret" not in stored
    assert "very-secret" not in repr(await find_model(UUID(a)))
    assert "llm" not in str((await omar.client.get("/openapi.json")).json()["paths"]).lower()


async def test_one_default(session: AsyncSession) -> None:
    session.add_all(LlmSettings(provider="openai", model="x") for _ in range(2))
    with pytest.raises(IntegrityError):
        await session.commit()


async def test_command(session: AsyncSession, a: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """The key is asked for, so it doesn't stay in the history of the terminal."""
    monkeypatch.setattr(cli, "getpass", lambda _: "typed-key")
    words = ["set-ai-model", "openai", "big", "--reasoning-effort", "low", "--workspace", a]
    await cli.run(cli.read_command(words))
    model = await find_model(UUID(a))
    assert (model.name, model.key, model.params) == (
        "big",
        "typed-key",
        {"reasoning_effort": "low"},
    )


async def test_command_unknown_business(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "getpass", lambda _: "")
    words = ["set-ai-model", "openai", "big", "--workspace", str(uuid4())]
    with pytest.raises(SystemExit, match="no such business"):
        await cli.run(cli.read_command(words))


async def test_one_open_handover(session: AsyncSession, omar: Person, a: str) -> None:
    await (await customer(a)).writes("Hi")
    chat = UUID((await only_chat(omar, a))["id"])

    def handover(**more) -> Handover:
        return Handover(
            workspace_id=UUID(a), conversation_id=chat, reason="other", message="x", **more
        )

    session.add_all([handover(resolved_at=text("now()")), handover()])
    await session.commit()
    session.add(handover())
    with pytest.raises(IntegrityError):
        await session.commit()

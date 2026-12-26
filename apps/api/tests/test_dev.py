"""The commands that play the customer while Meta isn't connected."""

from pathlib import Path

import httpx
import pytest

from app import dev
from app.core.config import get_settings
from tests.chats import chats, messages, only_chat
from tests.helpers import eventually
from tests.people import Person


async def run(*words: str) -> None:
    await dev.run(dev.read_command(list(words)))


async def test_a_customer_writes(omar: Person, a: str, workers: None) -> None:
    await run("create-channels", a)
    await run("create-channels", a)  # again: nothing changes
    await run("add-message", a, "instagram", "Sara", "--text", "Hi")

    async def arrived() -> bool:
        return len(await chats(omar, a)) == 1

    await eventually(arrived)
    chat = await only_chat(omar, a)
    assert (chat["channel"], chat["contact"]["name"]) == ("instagram", "Sara")

    await run("add-message", a, "instagram", "Sara", "--text", "Again")

    async def second() -> bool:
        return len(await messages(omar, a, chat["id"])) == 2

    await eventually(second)
    assert len(await chats(omar, a)) == 1, "the same name is the same customer"


@pytest.mark.parametrize(
    ("channel", "days", "state"),
    [
        ("whatsapp", "2", "template_only"),
        ("messenger", "2", "person_only"),
        ("messenger", "8", "closed"),
    ],
)
async def test_an_older_message(
    omar: Person, a: str, workers: None, channel: str, days: str, state: str
) -> None:
    await run("create-channels", a)
    await run("add-message", a, channel, "Sara", "--text", "Hi", "--days-ago", days)

    async def arrived() -> bool:
        return bool(await chats(omar, a))

    await eventually(arrived)
    assert (await only_chat(omar, a))["reply"]["state"] == state


async def test_an_image(omar: Person, a: str, workers: None, tmp_path: Path) -> None:
    picture = tmp_path / "blue.png"
    picture.write_bytes(b"\x89PNG\r\n\x1a\n picture")
    await run("create-channels", a)
    await run("add-message", a, "whatsapp", "Sara", "--image", str(picture))

    async def stored() -> bool:
        listed = await chats(omar, a)
        if not listed:
            return False
        [message] = await messages(omar, a, listed[0]["id"])
        return message["attachment"]["status"] == "stored"

    await eventually(stored)


async def test_demo(
    server: str, workers: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setattr(get_settings(), "api_url", server)
    await run("demo")
    assert "/local-login/as?email=omar@example.com" in capsys.readouterr().out
    async with httpx.AsyncClient(base_url=f"{server}/api/v1") as client:
        login = await client.post("/local-login/google", json={"email": "sara@example.com"})
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        [shop] = (await client.get("/me", headers=headers)).json()["workspaces"]
        path = f"/workspaces/{shop['id']}/conversations"

        async def all_arrived() -> bool:
            listed = (await client.get(path, headers=headers)).json()["items"]
            return len(listed) == 7

        await eventually(all_arrived)
    await run("demo")
    assert "already there" in capsys.readouterr().out


async def test_the_ai_answers_a_test_customer(omar: Person, a: str, workers: None) -> None:
    await run("create-channels", a)
    for _ in range(2):  # again: nothing changes
        await run("create-agent", a)
    now = {"delay_min_s": 0, "delay_max_s": 0, "human_first_s": 0}
    answer = await omar.patch(f"/workspaces/{a}/ai-controls", {"enabled": True, **now})
    assert answer.status_code == 200, answer.text
    await run("add-message", a, "whatsapp", "Sara", "--text", "I want to buy it")

    async def handed_over() -> bool:
        return bool(await chats(omar, a, handed_over=True))

    await eventually(handed_over)
    chat = await only_chat(omar, a)
    assert chat["ai"]["handover"]["reason_text"]
    assert (await messages(omar, a, chat["id"]))[0]["sender"]["type"] == "ai"


async def test_without_channels(a: str) -> None:
    with pytest.raises(SystemExit, match="create-channels"):
        await run("add-message", a, "whatsapp", "Sara", "--text", "Hi")


async def test_refuses_in_production(a: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "environment", "production")
    with pytest.raises(SystemExit, match="development"):
        await run("create-channels", a)

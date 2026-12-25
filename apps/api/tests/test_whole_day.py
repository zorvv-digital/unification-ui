"""The whole of milestone 1 as people use it, only through the API, with the real jobs running."""

import re
from uuid import UUID

import httpx

from app import dev
from tests.fakes import FakeEmail
from tests.helpers import eventually

API = "/api/v1"


class Browser:
    """One person's browser: keeps the login."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self.client = client
        self.headers: dict[str, str] = {}

    async def call(self, method: str, path: str, **options) -> dict:
        response = await self.client.request(method, API + path, headers=self.headers, **options)
        assert response.is_success, f"{method} {path}: {response.text}"
        return response.json() if response.content else {}

    async def log_in(self, path: str, body: dict) -> None:
        token = (await self.call("POST", f"/local-login/{path}", json=body))["access_token"]
        self.headers = {"Authorization": f"Bearer {token}"}


async def test_sign_up_to_reply(
    client: httpx.AsyncClient, emails: FakeEmail, workers: None
) -> None:
    omar, sara = Browser(client), Browser(client)

    # Omar signs up and creates his business.
    await omar.log_in(
        "sign-up", {"name": "Omar", "email": "omar@example.com", "password": "12345678"}
    )
    assert (await omar.call("GET", "/me"))["workspaces"] == []
    business = await omar.call(
        "POST", "/workspaces", json={"name": "Al Noor Mobiles", "accepted_terms": True}
    )
    wid = business["id"]

    # He invites Sara, who opens the emailed link and continues with Google.
    await omar.call("POST", f"/workspaces/{wid}/invites", json={"email": "sara@example.com"})
    await eventually(lambda: emails.sent[-1][0] == "sara@example.com")
    token = re.search(r"/invite/(\S+)", emails.sent[-1][2])[1]
    preview = await sara.call("GET", f"/invites/{token}")
    assert preview == {"workspace_name": "Al Noor Mobiles", "email": "sara@example.com"}
    await sara.log_in("google", {"email": "sara@example.com"})
    await sara.call("POST", f"/invites/{token}/accept")
    [joined] = (await sara.call("GET", "/me"))["workspaces"]
    assert (joined["id"], joined["role"]) == (wid, "sales")

    # A customer writes.
    for words in (
        ["create-channels", wid],
        ["add-message", wid, "instagram", "Khalid", "--text", "Is the blue one available?"],
    ):
        await dev.run(dev.read_command(words))
    found: list[dict] = []

    async def arrived() -> bool:
        found[:] = (await sara.call("GET", f"/workspaces/{wid}/conversations"))["items"]
        return bool(found)

    await eventually(arrived)
    [chat] = found
    assert (chat["contact"]["name"], chat["unread"]) == ("Khalid", 1)
    assert chat["waiting_since"]

    # Sara claims the chat and replies.
    path = f"/workspaces/{wid}/conversations/{chat['id']}"
    claimed = await sara.call("POST", f"{path}/claim")
    assert claimed["assigned_to"]["name"]
    body = {"type": "text", "text": "Yes, it's here.", "client_id": "c-1"}
    assert (await sara.call("POST", f"{path}/messages", json=body))["status"] == "queued"

    async def sent() -> bool:
        newest = (await sara.call("GET", f"{path}/messages"))["items"][0]
        return (newest["text"], newest["status"]) == ("Yes, it's here.", "sent")

    await eventually(sent)

    # Omar sees all of it.
    seen = await omar.call("GET", path)
    assert seen["last_message"]["text"] == "Yes, it's here."
    assert seen["waiting_since"] is None
    assert seen["assigned_to"] == claimed["assigned_to"]
    contact = await omar.call("GET", f"/workspaces/{wid}/contacts/{chat['contact']['id']}")
    assert contact["conversation_id"] == chat["id"]
    assert UUID(contact["id"])

"""Scenarios of channels/connection: connecting, listing, disconnecting."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import parse_qs, urlparse
from uuid import UUID

import httpx
import pytest
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.secrets import decrypt
from app.modules.channels.models import ChannelAccount, MetaConnectSession
from tests.chats import chats, only_chat
from tests.meta import PretendMeta, connected, deliver, refusal, sample
from tests.people import Person, add_member

OK = {"success": True}
OURS = {"data": [{"whatsapp_business_api_data": {"id": "1234567890", "name": "Our app"}}]}
OUR_PAGE_APP = {"data": [{"id": "1234567890", "name": "Our app"}]}
NOBODY: dict[str, Any] = {"data": []}
NUMBER = {
    "id": "1099",
    "display_phone_number": "+971 50 123 4567",
    "verified_name": "Al Noor Mobiles",
    "quality_rating": "GREEN",
}
SIGNUP = {"code": "AQB", "waba_id": "1023", "phone_number_id": "1099", "coexistence": False}
WA_APPS = "/v27.0/1023/subscribed_apps"
PAGE_APPS = "/v27.0/1122/subscribed_apps"
IG_APPS = "/v27.0/me/subscribed_apps"

WHATSAPP = {
    "GET /v27.0/oauth/access_token": {"access_token": "business-token"},
    "GET /v27.0/1099": NUMBER,
    f"POST {WA_APPS}": OK,
    f"GET {WA_APPS}": OURS,
    "POST /v27.0/1099/register": OK,
}
INSTAGRAM = {
    "POST /oauth/access_token": {"data": [{"access_token": "short", "user_id": "178"}]},
    "GET /access_token": {"access_token": "long", "token_type": "bearer", "expires_in": 5184000},
    "GET /v27.0/me": {"id": "7", "user_id": "178", "username": "alnoor", "name": "Al Noor"},
    f"POST {IG_APPS}": OK,
    f"GET {IG_APPS}": {"data": [{"subscribed_fields": ["messages"]}]},
}
MESSENGER = {
    "GET /v27.0/oauth/access_token": {"access_token": "user-token"},
    "GET /v27.0/me": {"id": "7"},
    "GET /v27.0/me/accounts": {
        "data": [
            {
                "id": "1122",
                "name": "Al Noor Mobiles",
                "access_token": "page-token",
                "picture": {"data": {"url": "https://cdn.example.com/p"}},
            },
            {"id": "3344", "name": "Second", "access_token": "second-token"},
            {"id": "5566", "name": "Only an editor"},
        ]
    },
    f"POST {PAGE_APPS}": OK,
    f"GET {PAGE_APPS}": OUR_PAGE_APP,
}


async def connect_whatsapp(who: Person, wid: str, **change: Any) -> httpx.Response:
    return await who.post(f"/workspaces/{wid}/channels/whatsapp/connect", SIGNUP | change)


async def listed(who: Person, wid: str) -> list[dict]:
    response = await who.get(f"/workspaces/{wid}/channels")
    assert response.status_code == 200
    return response.json()["items"]


async def the_row(session: AsyncSession) -> ChannelAccount:
    session.expire_all()
    return (await session.scalars(select(ChannelAccount))).one()


async def jobs_waiting(session: AsyncSession) -> list[tuple]:
    rows = await session.execute(text("SELECT task_name, args FROM procrastinate_jobs ORDER BY id"))
    return [tuple(row) for row in rows]


# WhatsApp


async def test_connected(meta: PretendMeta, omar: Person, a: str, session: AsyncSession) -> None:
    meta.answers = dict(WHATSAPP)
    response = await connect_whatsapp(omar, a)
    assert response.status_code == 201, response.text
    channel = response.json()
    assert (channel["type"], channel["status"]) == ("whatsapp", "connected")
    assert (channel["display_name"], channel["handle"]) == ("Al Noor Mobiles", "+971 50 123 4567")
    assert channel["connected_by"]["name"] == "Omar"
    assert meta.paths == [
        "GET /v27.0/oauth/access_token",
        "GET /v27.0/1099",
        f"POST {WA_APPS}",
        f"GET {WA_APPS}",
        "POST /v27.0/1099/register",
    ]
    row = await the_row(session)
    assert b"business-token" not in row.token_encrypted
    assert decrypt(row.token_encrypted) == "business-token"
    assert (row.waba_id, row.history_import_status) == ("1023", "none")
    assert meta.body()["pin"] == decrypt(row.pin_encrypted)
    assert await jobs_waiting(session) == []


async def test_coexistence(meta: PretendMeta, omar: Person, a: str, session: AsyncSession) -> None:
    numbers = [
        NUMBER | {"id": "1", "is_on_biz_app": False},
        NUMBER | {"id": "1099", "is_on_biz_app": True},
    ]
    meta.answers = WHATSAPP | {"GET /v27.0/1023/phone_numbers": {"data": numbers}}
    response = await connect_whatsapp(omar, a, coexistence=True, phone_number_id=None)
    assert response.status_code == 201, response.text
    assert response.json()["history_import_status"] == "pending"
    assert "POST /v27.0/1099/register" not in meta.paths
    row = await the_row(session)
    assert row.external_id == "1099"
    assert await jobs_waiting(session) == [
        ("meta.coexistence_sync", {"channel_id": str(row.id), "what": "contacts"}),
        ("meta.coexistence_sync", {"channel_id": str(row.id), "what": "history"}),
    ]


async def test_expired_code(meta: PretendMeta, omar: Person, a: str) -> None:
    meta.answers = {"GET /v27.0/oauth/access_token": refusal(100, 36007)}
    response = await connect_whatsapp(omar, a)
    assert (response.status_code, response.json()["error"]) == (400, "meta_code_invalid")
    assert await listed(omar, a) == []


@pytest.mark.parametrize(
    ("answer", "status", "error"),
    [
        (refusal(200), 400, "meta_permission_missing"),
        (httpx.Response(503), 502, "meta_unavailable"),
        (refusal(133005), 400, "meta_error"),
    ],
)
async def test_meta_refuses(
    meta: PretendMeta, omar: Person, a: str, answer: httpx.Response, status: int, error: str
) -> None:
    meta.answers = WHATSAPP | {"GET /v27.0/1099": answer}
    response = await connect_whatsapp(omar, a)
    assert (response.status_code, response.json()["error"]) == (status, error)
    assert await listed(omar, a) == []


@pytest.mark.parametrize("wrong", ["../me", "1?x=1", "", "1/2"])
async def test_an_id_cant_be_an_address(omar: Person, a: str, wrong: str) -> None:
    for name in ("waba_id", "phone_number_id"):
        assert (await connect_whatsapp(omar, a, **{name: wrong})).status_code == 422


async def test_already_used(meta: PretendMeta, omar: Person, a: str, bilal: Person, b: str) -> None:
    meta.answers = dict(WHATSAPP)
    assert (await connect_whatsapp(omar, a)).status_code == 201
    before = await listed(omar, a)
    meta.calls.clear()
    response = await connect_whatsapp(bilal, b)
    assert (response.status_code, response.json()["error"]) == (409, "channel_in_use")
    assert "A" not in response.json()["message"].split()  # doesn't say which business
    assert f"POST {WA_APPS}" not in meta.paths
    assert (await listed(omar, a), await listed(bilal, b)) == (before, [])


async def test_no_r9(meta: PretendMeta, omar: Person, a: str, sara: Person) -> None:
    account = await connected(a, "whatsapp", "1099")
    base = f"/workspaces/{a}/channels"
    messenger = {"session_id": str(account.id), "page_id": "1"}
    answers = [
        await connect_whatsapp(sara, a),
        await sara.get(f"{base}/meta/config"),
        await sara.get(f"{base}/instagram/start"),
        await sara.post(f"{base}/messenger/pages", {"code": "1"}),
        await sara.post(f"{base}/messenger/connect", messenger),
        await sara.delete(f"{base}/{account.id}"),
    ]
    assert [(r.status_code, r.json()["error"]) for r in answers] == [(403, "forbidden")] * 6
    assert (await listed(sara, a))[0]["status"] == "connected"
    assert meta.calls == []


async def test_with_r9(meta: PretendMeta, people: Callable[..., Person], a: str) -> None:
    khalid = people("Khalid")
    await add_member(a, khalid, ["channels.manage"])
    meta.answers = dict(WHATSAPP)
    assert (await connect_whatsapp(khalid, a)).status_code == 201


async def test_subscription_missing_once(meta: PretendMeta, omar: Person, a: str) -> None:
    meta.answers = WHATSAPP | {f"GET {WA_APPS}": [NOBODY, OURS]}
    response = await connect_whatsapp(omar, a)
    assert response.json()["status"] == "connected"
    assert meta.paths.count(f"POST {WA_APPS}") == 2


async def test_still_missing(meta: PretendMeta, omar: Person, a: str) -> None:
    somebody_else = {"data": [{"whatsapp_business_api_data": {"id": "99"}}]}
    meta.answers = WHATSAPP | {f"GET {WA_APPS}": [NOBODY, somebody_else]}
    response = await connect_whatsapp(omar, a)
    assert (response.status_code, response.json()["error"]) == (502, "webhook_not_ready")
    assert await listed(omar, a) == []


# Instagram


async def start(who: Person, wid: str) -> str:
    """Gives the `state`."""
    response = await who.get(f"/workspaces/{wid}/channels/instagram/start")
    assert response.status_code == 200
    url = urlparse(response.json()["url"])
    query = parse_qs(url.query)
    assert (url.hostname, url.path) == ("www.instagram.com", "/oauth/authorize")
    assert query["client_id"] == ["555666"]
    assert query["redirect_uri"] == ["http://localhost:8000/api/v1/channels/instagram/callback"]
    return query["state"][0]


async def come_back(client: httpx.AsyncClient, **query: str) -> str:
    response = await client.get("/api/v1/channels/instagram/callback", params=query)
    assert response.status_code == 302
    return response.headers["location"].removeprefix("http://localhost:3000")


async def test_instagram_connected(
    meta: PretendMeta, client: httpx.AsyncClient, omar: Person, a: str, session: AsyncSession
) -> None:
    meta.answers = dict(INSTAGRAM)
    state = await start(omar, a)
    page = await come_back(client, state=state, code="AQD#_")
    assert page == f"/w/{a}/settings/channels?connected=instagram"
    form = parse_qs(meta.calls[0].content.decode())
    assert (form["code"], form["grant_type"]) == (["AQD"], ["authorization_code"])
    row = await the_row(session)
    assert (row.type, row.external_id, row.status) == ("instagram", "178", "connected")
    assert (row.display_name, row.handle, row.meta_person_id) == ("@alnoor", "alnoor", "7")
    assert decrypt(row.token_encrypted) == "long"
    assert row.token_expires_at > datetime.now(UTC) + timedelta(days=59)
    # The same address again, for example with the browser's back button.
    assert await come_back(client, state=state, code="AQD") == "/?error=session_expired"


async def test_bad_state(
    meta: PretendMeta, client: httpx.AsyncClient, omar: Person, a: str, session: AsyncSession
) -> None:
    assert await come_back(client, state="unknown", code="1") == "/?error=session_expired"
    state = await start(omar, a)
    await session.execute(update(MetaConnectSession).values(expires_at=datetime.now(UTC)))
    await session.commit()
    page = await come_back(client, state=state, code="1")
    assert page == f"/w/{a}/settings/channels?error=session_expired"
    assert await listed(omar, a) == []
    assert meta.calls == []


async def test_the_person_says_no(
    meta: PretendMeta, client: httpx.AsyncClient, omar: Person, a: str
) -> None:
    page = await come_back(client, state=await start(omar, a), error="access_denied")
    assert page == f"/w/{a}/settings/channels?error=access_denied"


async def test_rights_lost_while_at_instagram(
    meta: PretendMeta,
    client: httpx.AsyncClient,
    people: Callable[..., Person],
    omar: Person,
    a: str,
) -> None:
    khalid = people("Khalid")
    member = await add_member(a, khalid, ["channels.manage"])
    state = await start(khalid, a)
    await omar.patch(f"/workspaces/{a}/members/{member}", {"permissions": []})
    page = await come_back(client, state=state, code="1")
    assert page == f"/w/{a}/settings/channels?error=forbidden"
    assert await listed(omar, a) == []


async def test_instagram_already_used(
    meta: PretendMeta, client: httpx.AsyncClient, omar: Person, a: str, bilal, b: str
) -> None:
    await connected(b, "instagram", "178")
    meta.answers = dict(INSTAGRAM)
    page = await come_back(client, state=await start(omar, a), code="1")
    assert page == f"/w/{a}/settings/channels?error=channel_in_use"


# Messenger


async def pages(who: Person, wid: str) -> dict:
    response = await who.post(f"/workspaces/{wid}/channels/messenger/pages", {"code": "AQC"})
    assert response.status_code == 200, response.text
    return response.json()


async def pick(who: Person, wid: str, session_id: str, page_id: str = "1122") -> httpx.Response:
    body = {"session_id": session_id, "page_id": page_id}
    return await who.post(f"/workspaces/{wid}/channels/messenger/connect", body)


async def test_pick_page(
    meta: PretendMeta, omar: Person, a: str, b: str, session: AsyncSession
) -> None:
    await connected(b, "messenger", "3344")
    meta.answers = dict(MESSENGER)
    found = await pages(omar, a)
    assert found["pages"] == [
        {
            "id": "1122",
            "name": "Al Noor Mobiles",
            "picture_url": "https://cdn.example.com/p",
            "in_use": False,
        },
        {"id": "3344", "name": "Second", "picture_url": None, "in_use": True},
    ]
    assert "token" not in str(found)
    kept = await session.scalar(select(MetaConnectSession.payload_encrypted))
    assert b"page-token" not in kept

    assert (await pick(omar, a, found["session_id"], "9")).status_code == 422
    response = await pick(omar, a, found["session_id"])
    assert response.status_code == 201, response.text
    assert (response.json()["type"], response.json()["status"]) == ("messenger", "connected")
    subscribe = next(call for call in meta.calls if call.method == "POST")
    assert "message_echoes" in subscribe.url.params["subscribed_fields"]
    row = await session.scalar(select(ChannelAccount).where(ChannelAccount.workspace_id == UUID(a)))
    assert (decrypt(row.token_encrypted), row.meta_person_id) == ("page-token", "7")
    assert (await pick(omar, a, found["session_id"])).status_code == 410


async def test_no_pages(meta: PretendMeta, omar: Person, a: str) -> None:
    meta.answers = MESSENGER | {"GET /v27.0/me/accounts": NOBODY}
    assert (await pages(omar, a))["pages"] == []


async def test_a_list_of_pages_belongs_to_who_asked(
    meta: PretendMeta, omar: Person, a: str, bilal: Person, b: str, people
) -> None:
    meta.answers = dict(MESSENGER)
    mine = (await pages(omar, a))["session_id"]
    khalid = people("Khalid")
    await add_member(a, khalid, ["channels.manage"])
    assert (await pick(bilal, b, mine)).status_code == 410
    assert (await pick(khalid, a, mine)).status_code == 410


async def test_more_pages_than_one_answer_holds(meta: PretendMeta, omar: Person, a: str) -> None:
    def answer(request: httpx.Request) -> dict:
        after = request.url.params.get("after")
        page = {"id": after or "0", "name": "P", "access_token": "t"}
        more = {} if after else {"next": "https://…", "cursors": {"after": "77"}}
        return {"data": [page], "paging": more}

    meta.answers = MESSENGER | {"GET /v27.0/me/accounts": answer}
    assert [page["id"] for page in (await pages(omar, a))["pages"]] == ["0", "77"]


# The list, disconnecting


async def test_list(meta: PretendMeta, omar: Person, a: str, sara: Person) -> None:
    await connected(a, "whatsapp", "1099")
    [channel] = await listed(sara, a)
    assert channel["display_name"] == "Al Noor Mobiles"
    assert not [name for name in channel if "token" in name or "pin" in name]


async def test_config(meta: PretendMeta, omar: Person, a: str) -> None:
    response = await omar.get(f"/workspaces/{a}/channels/meta/config")
    assert response.json() == {
        "app_id": "1234567890",
        "graph_version": "v27.0",
        "wa_config_id": "456",
        "fb_login_config_id": "789",
    }


async def test_disconnect(
    meta: PretendMeta, client: httpx.AsyncClient, omar: Person, a: str, session: AsyncSession
) -> None:
    meta.answers = WHATSAPP | {f"DELETE {WA_APPS}": OK}
    channel = (await connect_whatsapp(omar, a)).json()
    await deliver(client, sample("whatsapp_text"))
    response = await omar.delete(f"/workspaces/{a}/channels/{channel['id']}")
    assert response.status_code == 204
    assert meta.paths[-1] == f"DELETE {WA_APPS}"
    row = await the_row(session)
    assert (row.status, row.token_encrypted) == ("disconnected", None)
    assert row.disconnected_at is not None
    chat = await only_chat(omar, a)  # the conversation is kept
    assert chat["channel_status"] == "disconnected"


async def test_reconnect(
    meta: PretendMeta, client: httpx.AsyncClient, omar: Person, a: str
) -> None:
    meta.answers = WHATSAPP | {f"DELETE {WA_APPS}": OK}
    channel = (await connect_whatsapp(omar, a)).json()
    pin = meta.body()["pin"]
    await deliver(client, sample("whatsapp_text"))
    chat = await only_chat(omar, a)
    await omar.delete(f"/workspaces/{a}/channels/{channel['id']}")
    again = (await connect_whatsapp(omar, a)).json()
    assert (again["id"], again["status"]) == (channel["id"], "connected")
    assert meta.body()["pin"] == pin
    more = sample("whatsapp_text")
    more["entry"][0]["changes"][0]["value"]["messages"][0]["id"] = "wamid.more"
    await deliver(client, more)
    [same] = await chats(omar, a)
    assert (same["id"], same["channel_status"], same["unread"]) == (chat["id"], "connected", 2)


async def test_disconnect_works_without_meta(
    meta: PretendMeta, omar: Person, a: str, session: AsyncSession
) -> None:
    account = await connected(a, "messenger", "1122")
    meta.answers = {f"DELETE {PAGE_APPS}": refusal(190)}
    assert (await omar.delete(f"/workspaces/{a}/channels/{account.id}")).status_code == 204
    assert (await the_row(session)).status == "disconnected"


async def test_another_number_of_the_same_account_keeps_its_messages(
    meta: PretendMeta, omar: Person, a: str
) -> None:
    first = await connected(a, "whatsapp", "1", waba_id="1023")
    second = await connected(a, "whatsapp", "2", waba_id="1023")
    meta.answers = {f"DELETE {WA_APPS}": OK}
    await omar.delete(f"/workspaces/{a}/channels/{first.id}")
    assert meta.calls == []
    await omar.delete(f"/workspaces/{a}/channels/{second.id}")
    assert meta.paths == [f"DELETE {WA_APPS}"]


async def test_other_business_channel(
    meta: PretendMeta, omar: Person, a: str, b: str, session: AsyncSession
) -> None:
    account = await connected(b, "whatsapp", "1099")
    assert (await omar.delete(f"/workspaces/{a}/channels/{account.id}")).status_code == 404
    assert (await the_row(session)).status == "connected"


async def test_the_stand_in_connects_everything(
    client: httpx.AsyncClient, omar: Person, a: str
) -> None:
    """So the Channels page can be built without a Meta account."""
    assert (await connect_whatsapp(omar, a, phone_number_id=None)).status_code == 201
    found = await pages(omar, a)
    page = found["pages"][0]["id"]
    assert (await pick(omar, a, found["session_id"], page)).status_code == 201
    url = (await omar.get(f"/workspaces/{a}/channels/instagram/start")).json()["url"]
    response = await client.get(url.removeprefix("http://localhost:8000"))
    assert response.headers["location"].endswith("?connected=instagram")
    assert {channel["type"] for channel in await listed(omar, a)} == {
        "whatsapp",
        "instagram",
        "messenger",
    }

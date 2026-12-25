"""Scenarios: platform/admin-panel."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app import cli
from app.modules.channels.models import ChannelAccount
from app.modules.identity.models import User, Workspace
from app.modules.inbox.jobs import send_message
from app.modules.inbox.models import Conversation
from app.modules.inbox.schemas import NewMessage
from app.modules.inbox.sending import send
from app.modules.plans.models import UsageEvent
from app.modules.plans.service import record_usage
from tests.chats import account_of, chats, customer, messages, only_chat, sent
from tests.people import Person, add_member

BUSINESSES = "/admin/workspaces"
CALLS = [
    ("GET", "", None),
    ("GET", "/{id}/limits", None),
    ("PUT", "/{id}/limits", {"members": 40}),
    ("POST", "/{id}/block", None),
    ("POST", "/{id}/unblock", None),
]


@pytest.fixture
async def verde(people) -> Person:
    """Someone of our own team."""
    verde = people("Verde")
    await verde.get("/me")  # the first login makes the account
    await cli.make_platform_admin("VERDE@example.com")
    return verde


async def rows(verde: Person, **query) -> list[dict]:
    response = await verde.get(BUSINESSES, **query)
    assert response.status_code == 200, response.text
    return response.json()["items"]


@pytest.mark.parametrize(("method", "path", "body"), CALLS)
async def test_business_owner(omar: Person, a: str, method: str, path: str, body) -> None:
    answer = await omar.call(method, BUSINESSES + path.format(id=a), json=body)
    assert (answer.status_code, answer.json()["error"]) == (404, "not_found")


async def test_not_logged_in(omar: Person) -> None:
    assert (await omar.client.get(f"/api/v1{BUSINESSES}")).status_code == 401


async def test_platform_admin(verde: Person, omar: Person, a: str) -> None:
    assert (await verde.get("/me")).json()["user"]["is_platform_admin"] is True
    assert (await omar.get("/me")).json()["user"]["is_platform_admin"] is False
    [business] = await rows(verde)
    assert business == {
        "id": a,
        "name": "A",
        "owner_email": "omar@example.com",
        "members": {"used": 1, "limit": 20},
        "ai_replies_this_month": 0,
        "channels": {"connected": 0, "disconnected": []},
        "status": "active",
    }


async def test_the_script_needs_an_account(session: AsyncSession) -> None:
    with pytest.raises(SystemExit, match="log in once"):
        await cli.make_platform_admin("nobody@example.com")
    assert await session.scalar(select(User).where(User.is_platform_admin)) is None


async def test_search(verde: Person, omar: Person, a: str, bilal: Person) -> None:
    await bilal.new_workspace("Verde Perfumes")
    assert {row["name"] for row in await rows(verde)} == {"A", "Verde Perfumes"}
    assert [row["name"] for row in await rows(verde, q="perf")] == ["Verde Perfumes"]
    assert [row["name"] for row in await rows(verde, q="OMAR@")] == ["A"]
    assert await rows(verde, q="%") == []


async def test_counts(verde: Person, a: str, b: str, session: AsyncSession) -> None:
    now = datetime.now(UTC)
    for number in range(3):
        await record_usage(session, UUID(a), "ai_reply", "m", 1, 1, None, f"{number}")
    await record_usage(session, UUID(a), "playground", "m", 1, 1, None, "other kind")
    await record_usage(session, UUID(a), "ai_reply", "m", 1, 1, None, "old")
    await session.commit()
    last_month = now.replace(day=1) - timedelta(days=2)
    await session.execute(
        update(UsageEvent).where(UsageEvent.idempotency_key == "old").values(created_at=last_month)
    )
    await session.commit()
    counts = {row["name"]: row["ai_replies_this_month"] for row in await rows(verde)}
    assert counts == {"A": 3, "B": 0}


async def test_pages(verde: Person, omar: Person, session: AsyncSession) -> None:
    await omar.get("/me")
    session.add_all(Workspace(name=f"W{number:02}", owner_id=omar.id) for number in range(51))
    await session.commit()
    first = (await verde.get(BUSINESSES)).json()
    second = (await verde.get(BUSINESSES, cursor=first["next_cursor"])).json()
    names = {row["name"] for row in first["items"] + second["items"]}
    assert (len(first["items"]), len(second["items"]), len(names)) == (50, 1, 51)


async def test_disconnected_channel(verde: Person, a: str, session: AsyncSession) -> None:
    account = await account_of(a, "whatsapp")
    row = (await rows(verde))[0]
    assert row["channels"] == {"connected": 3, "disconnected": []}
    await session.execute(
        update(ChannelAccount).where(ChannelAccount.id == account.id).values(status="needs_reauth")
    )
    await session.commit()
    row = (await rows(verde))[0]
    assert row["channels"] == {"connected": 2, "disconnected": ["whatsapp"]}


async def test_no_chats(verde: Person, a: str) -> None:
    await (await customer(a, name="Secretname")).writes("secret words")
    for method, path, body in CALLS:
        answer = await verde.call(method, BUSINESSES + path.format(id=a), json=body)
        assert answer.status_code == 200, answer.text
        assert "secret" not in answer.text.lower()
    # Being one of us doesn't open a business either.
    assert (await verde.get(f"/workspaces/{a}/conversations")).status_code == 404


async def test_20_to_40(verde: Person, omar: Person, a: str, bilal: Person, b: str, people) -> None:
    for number in range(19):
        await add_member(a, people(f"M{number}"))
    invite = {"email": "new@example.com"}
    assert (await omar.post(f"/workspaces/{a}/invites", invite)).status_code == 403

    changed = await verde.put(f"{BUSINESSES}/{a}/limits", {"members": 40})
    assert changed.status_code == 200, changed.text
    assert changed.json()["members"] == {"used": 20, "limit": 40}
    assert (await omar.post(f"/workspaces/{a}/invites", invite)).status_code == 201
    limits = (await verde.get(f"{BUSINESSES}/{b}/limits")).json()
    assert limits["members"] == {"used": 1, "limit": 20}
    assert limits["products"] == {"used": 0, "limit": 5000}


async def test_lowered_below_use(verde: Person, omar: Person, a: str) -> None:
    for name in ("One", "Two"):
        await omar.post(f"/workspaces/{a}/products", {"name": name})
    changed = await verde.put(f"{BUSINESSES}/{a}/limits", {"products": 1})
    assert changed.json()["products"] == {"used": 2, "limit": 1}
    assert len((await omar.get(f"/workspaces/{a}/products")).json()["items"]) == 2
    assert (await omar.post(f"/workspaces/{a}/products", {"name": "Three"})).status_code == 403


@pytest.mark.parametrize("value", [-1, 1.5, "40", None])
async def test_bad_number(verde: Person, a: str, value) -> None:
    answer = await verde.put(f"{BUSINESSES}/{a}/limits", {"members": value})
    assert answer.status_code == 422
    assert "members" in answer.json()["fields"]


async def test_unknown_business(verde: Person) -> None:
    for method, path, body in CALLS[1:]:
        answer = await verde.call(method, BUSINESSES + path.format(id=uuid4()), json=body)
        assert answer.status_code == 404


async def test_blocked(verde: Person, omar: Person, sara: Person, a: str) -> None:
    blocked = await verde.post(f"{BUSINESSES}/{a}/block")
    assert (blocked.status_code, blocked.json()["status"]) == (200, "blocked")
    for who in (omar, sara):
        for path in ("conversations", "contacts", "products", "members", "events"):
            answer = await who.get(f"/workspaces/{a}/{path}")
            assert answer.status_code == 403
            assert answer.json() == {
                "error": "workspace_blocked",
                "message": "Your account is blocked. Contact us.",
            }
        [business] = (await who.get("/me")).json()["workspaces"]
        assert business["status"] == "blocked"


async def test_unblocked(verde: Person, omar: Person, a: str) -> None:
    await verde.post(f"{BUSINESSES}/{a}/block")
    unblocked = await verde.post(f"{BUSINESSES}/{a}/unblock")
    assert unblocked.json()["status"] == "active"
    assert (await omar.get(f"/workspaces/{a}/conversations")).status_code == 200


async def test_blocked_business_stays_hidden_from_others(
    verde: Person, bilal: Person, a: str
) -> None:
    await verde.post(f"{BUSINESSES}/{a}/block")
    assert (await bilal.get(f"/workspaces/{a}/conversations")).status_code == 404


async def test_customer_writes_while_blocked(verde: Person, omar: Person, a: str) -> None:
    sara = await customer(a)
    await sara.writes("Before")
    await verde.post(f"{BUSINESSES}/{a}/block")
    await sara.writes("During")
    await verde.post(f"{BUSINESSES}/{a}/unblock")
    chat = await only_chat(omar, a)
    assert [m["text"] for m in await messages(omar, a, chat["id"])] == ["During", "Before"]


async def test_no_ai_reply_leaves_while_blocked(
    verde: Person, omar: Person, a: str, session: AsyncSession
) -> None:
    sent().clear()
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    conversation = await session.get_one(Conversation, UUID(chat["id"]))
    message = await send(
        session, conversation, NewMessage(type="text", text="Hello", client_id="1"), "ai"
    )
    await verde.post(f"{BUSINESSES}/{a}/block")
    await send_message(str(message.id))
    assert sent() == []


async def test_only_that_business(
    verde: Person, omar: Person, a: str, bilal: Person, b: str
) -> None:
    await verde.post(f"{BUSINESSES}/{a}/block")
    assert await chats(bilal, b) == []
    # A person in both can still use the active one.
    await add_member(b, omar)
    assert (await omar.get(f"/workspaces/{a}/conversations")).status_code == 403
    assert (await omar.get(f"/workspaces/{b}/conversations")).status_code == 200

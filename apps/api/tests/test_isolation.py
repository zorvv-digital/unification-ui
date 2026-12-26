"""Business A never sees data of business B: for every table and every call.

A new table or a new call fails here until it is covered.
"""

import re
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import tables  # noqa: F401
from app.core.db import Base
from app.main import app
from app.modules.ai.models import (
    AiDebugLog,
    AiPlatformSwitch,
    AiRun,
    AiSettings,
    Handover,
    LlmSettings,
)
from app.modules.channels.models import MetaConnectSession
from app.modules.plans.service import count_usage, get_usage, record_usage, set_limits
from tests.chats import customer, leaves, only_chat, reply
from tests.people import Person, add_member

W = "/api/v1/workspaces/{wid}"
CALLS = [
    (method.upper(), path, call)
    for path, methods in app.openapi()["paths"].items()
    if path.startswith(W)
    for method, call in methods.items()
]
# Tables of one business that have no `workspace_id`, and through which table they get it.
THROUGH = {
    "conversation_reads": "conversations",
    "offer_products": "offers",
    "ai_debug_log": "ai_runs",
}
# Everything else that has no business: people, login, our own settings, deliveries of a platform.
SHARED = {
    "users",
    "plans",
    "workspaces",
    "webhook_events",
    "local_accounts",
    "local_login_links",
}
MARK = "zzsecretzz"
PDF = b"%PDF-1.7 " + MARK.encode()


async def fill(owner: Person, wid: str, people, session: AsyncSession) -> None:
    """At least one row in every table of a business, with MARK in every text."""
    base = f"/workspaces/{wid}"

    async def post(path: str, body: dict | None = None, **options) -> dict:
        response = await owner.post(base + path, body, **options)
        assert response.is_success, f"{path}: {response.text}"
        return response.json()

    await add_member(wid, people(MARK.title()))
    await post("/invites", {"email": f"invited-{MARK}@example.com"})
    field = await post("/contact-fields", {"label": MARK})
    await (await customer(wid, name=MARK)).writes(MARK)
    chat = await only_chat(owner, wid)
    contact = f"{base}/contacts/{chat['contact']['id']}"
    change = {"agreed_to_offers": True, "fields": {field["id"]: MARK}}
    assert (await owner.patch(contact, change)).is_success
    assert (await owner.post(f"{base}/conversations/{chat['id']}/read")).is_success
    await post(f"/conversations/{chat['id']}/notes", {"text": MARK})
    upload = await post("/uploads", files={"file": (f"{MARK}.pdf", PDF)})
    sent = await reply(owner, wid, chat["id"], MARK, type="document", upload_id=upload["upload_id"])
    await leaves(sent)
    await post("/uploads", files={"file": (f"{MARK}.pdf", PDF)})
    failed = await reply(owner, wid, chat["id"], "fail")
    await leaves(failed)
    await post("/quick-replies", {"title": MARK, "body": MARK})
    product = await post("/products", {"name": MARK, "category": MARK})
    await post("/products/import", files={"file": ("a.csv", f"name\n{MARK}".encode())})
    await post("/files", files={"file": (f"{MARK}.pdf", PDF)})
    await post("/instructions", {"name": MARK, "description": MARK, "body": MARK})
    await post(
        "/offers",
        {
            "title": MARK,
            "discount_type": "aed",
            "discount_value": "1",
            "valid_to": "2099-01-01",
            "all_products": False,
            "product_ids": [product["id"]],
        },
    )
    await post("/playground/messages", {"text": MARK})
    tag = await post("/tags", {"name": MARK, "description": MARK, "color": "red"})
    tags = f"/contacts/{chat['contact']['id']}/tags"
    await post(tags, {"tag_id": tag["id"]})
    [example, *_] = (await owner.get(f"{base}/tags")).json()["items"]
    assert (await owner.delete(f"{base}{tags}/{example['id']}")).is_success  # a block
    # No screen makes these yet.
    await set_limits(session, UUID(wid), {"products": 4000}, set_by=owner.id)
    await record_usage(session, UUID(wid), "ai_reply", MARK, 1, 1, None, str(uuid4()))
    session.add(
        MetaConnectSession(
            workspace_id=UUID(wid),
            user_id=owner.id,
            kind="instagram",
            state=str(uuid4()),
            expires_at=datetime.now(UTC) + timedelta(minutes=10),
        )
    )
    chat_id = UUID(chat["id"])
    run_id = await session.scalar(select(AiRun.id).where(AiRun.conversation_id == chat_id).limit(1))
    business = {"workspace_id": UUID(wid)}
    session.add_all(
        [
            LlmSettings(**business, provider="openai", model=MARK),
            AiPlatformSwitch(**business, platform="whatsapp", enabled=True),
            AiSettings(
                **business,
                enabled=False,
                delay_min_s=1,
                delay_max_s=1,
                human_first_s=1,
                hours_enabled=False,
                hours=[],
                away_text=MARK,
                away_says_ai=True,
            ),
            Handover(**business, conversation_id=chat_id, reason="other", message=MARK),
        ]
    )
    await session.flush()
    session.add(AiDebugLog(run_id=run_id, payload={"prompt": MARK}))
    await session.commit()


async def ids_in(session: AsyncSession, wid: str) -> dict[str, list[str]]:
    """Table name -> ids of this business's rows."""
    found = {}
    for table in Base.metadata.sorted_tables:
        if "workspace_id" in table.c:
            key = table.c.get("id", table.c.workspace_id)
            rows = await session.scalars(select(key).where(table.c.workspace_id == UUID(wid)))
            found[table.name] = [str(row) for row in rows]
    return found


@pytest.fixture
async def both(omar, a, bilal, b, people, session: AsyncSession) -> dict[str, list[str]]:
    """Both businesses are full of data. Gives the ids of B's rows."""
    await fill(bilal, b, people, session)
    await customer(a)  # gives A its channels
    return await ids_in(session, b)


async def test_every_table_is_covered(both: dict, b: str, session: AsyncSession) -> None:
    assert [table for table, ids in both.items() if not ids] == []
    all_tables = {table.name for table in Base.metadata.sorted_tables}
    assert all_tables - both.keys() == SHARED | THROUGH.keys()
    for child, parent in THROUGH.items():
        table = Base.metadata.tables[child]
        [link] = [c for c in table.c for key in c.foreign_keys if key.column.table.name == parent]
        rows = await session.scalar(
            select(func.count()).select_from(table).where(link.in_(map(UUID, both[parent])))
        )
        assert rows, child


async def test_nobody_opens_another_business(omar: Person, both: dict, b: str) -> None:
    """Omar uses B's address with his own login."""
    for method, path, call in CALLS:
        answer = await omar.call(method, _fill_in(path, b, both), **_body(call))
        assert answer.status_code == 404, f"{method} {path}: {answer.status_code}"


async def test_rows_of_another_business_dont_exist(
    omar: Person, both: dict, a: str, b: str, bilal: Person, session: AsyncSession
) -> None:
    """Omar uses his own address with the ids of B's rows. Nothing in B changes."""
    before = await _everything(session)
    checked = 0
    for method, path, call in CALLS:
        if path.count("{") > 1 and "{platform}" not in path:
            answer = await omar.call(method, _fill_in(path, a, both), **_body(call))
            assert answer.status_code == 404, f"{method} {path}: {answer.text}"
            checked += 1
    assert checked > 20
    assert await _everything(session) == before


async def test_lists_hold_only_their_own(omar: Person, both: dict, a: str) -> None:
    """Every list and every search of A, while B is full of the same kind of rows."""
    b_ids = {id for ids in both.values() for id in ids}
    checked = 0
    for method, path, _ in CALLS:
        if method != "GET" or path.count("{") > 1 or path.endswith("/events"):
            continue
        for query in ({}, {"q": MARK}):
            answer = await omar.get(path.replace("{wid}", a).removeprefix("/api/v1"), **query)
            assert answer.status_code == 200, path
            assert MARK not in answer.text.lower(), path
            assert not b_ids & set(re.findall(r"[0-9a-f-]{36}", answer.text)), path
            checked += 1
    assert checked > 20


async def test_the_owner_does_see_it(bilal: Person, both: dict, b: str) -> None:
    """The other way round, so that the tests above can't pass by finding nothing at all."""
    for part in ("conversations", "contacts", "products", "files", "instructions", "offers"):
        assert MARK in (await bilal.get(f"/workspaces/{b}/{part}")).text.lower(), part


_TABLE_OF = {
    "member_id": "memberships",
    "invite_id": "invites",
    "conversation_id": "conversations",
    "message_id": "messages",
    "quick_reply_id": "quick_replies",
    "contact_id": "contacts",
    "field_id": "contact_fields",
    "product_id": "products",
    "import_id": "product_imports",
    "file_id": "files",
    "instruction_id": "instructions",
    "offer_id": "offers",
    "channel_id": "channel_accounts",
    "version_id": "agent_versions",
    "reply_id": "playground_messages",
    "tag_id": "tags",
}


def _fill_in(path: str, wid: str, rows: dict[str, list[str]]) -> str:
    path = path.removeprefix("/api/v1").replace("{wid}", wid)
    path = path.replace("{platform}", "whatsapp")
    return re.sub(r"\{(\w+)\}", lambda name: rows[_TABLE_OF[name[1]]][0], path)


# A valid body per call, so that the answer is about the business and not about the form.
_BODIES = {
    "WorkspaceSettingsChange": {"name": "Mine"},
    "PermissionsChange": {"permissions": []},
    "NewInvite": {"email": "x@example.com"},
    "NewMessage": {"type": "text", "text": "Hi", "client_id": "1"},
    "NewNote": {"text": "Hi"},
    "Converted": {"converted": True},
    "NewAssignee": {"member_id": str(uuid4())},
    "NewQuickReply": {"title": "Mine", "body": "Mine"},
    "QuickReplyChange": {"title": "Mine"},
    "NewContact": {"name": "Mine", "phone": "0501234567"},
    "ContactChange": {"name": "Mine"},
    "NewContactField": {"label": "Mine"},
    "ContactFieldChange": {"label": "Mine"},
    "NewProduct": {"name": "Mine"},
    "ProductChange": {"name": "Mine"},
    "FileChange": {"name": "Mine"},
    "NewInstruction": {"name": "Mine", "description": "Mine", "body": "Mine"},
    "InstructionChange": {"name": "Mine"},
    "AiControlsChange": {"delay_max_s": 60},
    "Switch": {"enabled": False},
    "NewPlaygroundMessage": {"text": "Hi"},
    "SaveVersion": {},
    "NewTag": {"name": "Mine", "color": "red"},
    "TagChange": {"name": "Mine"},
    "AddedTag": {"tag_id": str(uuid4())},
    "TaggingSettings": {"auto_tagging": False},
    "NewReport": {"feedback": "Shorter"},
    "NewOffer": {
        "title": "Mine",
        "discount_type": "aed",
        "discount_value": "1",
        "valid_to": "2099-01-01",
    },
    "OfferChange": {"title": "Mine"},
    "WhatsAppConnect": {"code": "1", "waba_id": "1", "coexistence": False},
    "MessengerCode": {"code": "1"},
    "MessengerConnect": {"session_id": str(uuid4()), "page_id": "1"},
}


def _body(call: dict) -> dict:
    content = call.get("requestBody", {}).get("content", {})
    if "multipart/form-data" in content:
        return {"files": {"file": ("a.pdf", PDF)}}
    if not content:
        return {}
    schema = content["application/json"]["schema"]["$ref"].rsplit("/", 1)[1]
    return {"json": _BODIES[schema]}


async def _everything(session: AsyncSession) -> dict[str, list[str]]:
    """All rows of all tables of businesses. "Last active" changes with every call."""
    await session.rollback()
    found = {}
    for table in Base.metadata.sorted_tables:
        rows = await session.execute(text(f'SELECT to_jsonb(t) FROM "{table.name}" t'))
        kept = [{k: v for k, v in row[0].items() if k != "last_active_at"} for row in rows]
        found[table.name] = sorted(map(str, kept))
    return found


async def test_limits_and_use_are_per_business(
    session: AsyncSession, both: dict, a: str, b: str
) -> None:

    day = (datetime.now(UTC) - timedelta(days=1), datetime.now(UTC) + timedelta(days=1))
    assert await count_usage(session, UUID(a), "ai_reply", *day) == 0
    assert await count_usage(session, UUID(b), "ai_reply", *day) == 1
    assert await get_usage(session, UUID(a), "products") == (0, 5000)
    assert (await get_usage(session, UUID(b), "products"))[1] == 4000

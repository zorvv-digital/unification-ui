"""Scenarios: business/workspaces, business/login (server part), access."""

import asyncio
from collections.abc import Callable
from datetime import timedelta
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.local.auth import make_token
from app.modules.identity.models import Membership, User, Workspace
from tests.people import Person, add_member

People = Callable[..., Person]


async def test_created(people: People) -> None:
    omar = people("Omar")

    response = await omar.post("/workspaces", {"name": " Test Perfumes ", "accepted_terms": True})

    assert response.status_code == 201
    created = response.json()
    assert created == {"id": created["id"], "name": "Test Perfumes", "role": "owner"}
    me = (await omar.get("/me")).json()
    assert me["user"]["name"] == "Omar"
    [workspace] = me["workspaces"]
    assert workspace["id"] == created["id"]
    assert workspace["timezone"] == "Asia/Dubai"
    assert workspace["status"] == "active"
    assert len(workspace["permissions"]) == 13


async def test_only_one_owner(people: People, session: AsyncSession) -> None:
    omar, sara = people("Omar"), people("Sara")
    a = await omar.new_workspace()
    member_id = await add_member(a, sara)
    with pytest.raises(IntegrityError, match="uq_memberships_one_owner"):
        await session.execute(
            text("UPDATE memberships SET role = 'owner' WHERE id = :id"), {"id": member_id}
        )


@pytest.mark.parametrize("name", ["", "   ", "x" * 101])
async def test_bad_name(people: People, session: AsyncSession, name: str) -> None:
    response = await people("Omar").post("/workspaces", {"name": name, "accepted_terms": True})

    assert response.status_code == 422
    assert response.json()["fields"].keys() == {"name"}
    assert await session.scalar(select(func.count()).select_from(Workspace)) == 0


async def test_terms_not_accepted(people: People) -> None:
    response = await people("Omar").post("/workspaces", {"name": "A", "accepted_terms": False})

    assert response.status_code == 422
    assert response.json()["fields"] == {"accepted_terms": "Accept the Terms to continue."}


async def test_double_click(people: People, session: AsyncSession) -> None:
    omar = people("Omar")
    await omar.get("/me")

    ids = await asyncio.gather(omar.new_workspace(), omar.new_workspace())

    assert ids[0] == ids[1]
    assert await session.scalar(select(func.count()).select_from(Workspace)) == 1


async def test_same_name_later_is_another_business(people: People, session: AsyncSession) -> None:
    omar = people("Omar")
    first = await omar.new_workspace()
    await session.execute(text("UPDATE workspaces SET created_at = now() - interval '61 s'"))
    await session.commit()

    assert await omar.new_workspace() != first


async def test_last_used_business(people: People) -> None:
    omar = people("Omar")
    a, b = await omar.new_workspace("A"), await omar.new_workspace("B")

    async def order() -> list[str]:
        return [w["id"] for w in (await omar.get("/me")).json()["workspaces"]]

    assert await order() == [b, a]
    # Switch
    assert (await omar.put("/me/current-workspace", {"workspace_id": a})).status_code == 204
    assert await order() == [a, b]


async def test_switch_to_a_business_of_someone_else(people: People) -> None:
    omar, bilal = people("Omar"), people("Bilal")
    a, b = await omar.new_workspace("A"), await bilal.new_workspace("B")

    response = await omar.put("/me/current-workspace", {"workspace_id": b})

    assert response.status_code == 404
    assert [w["id"] for w in (await omar.get("/me")).json()["workspaces"]] == [a]


async def test_no_business(people: People) -> None:
    assert (await people("Omar").get("/me")).json()["workspaces"] == []


async def test_change_timezone(people: People) -> None:
    omar = people("Omar")
    a = await omar.new_workspace("A")

    response = await omar.patch(f"/workspaces/{a}", {"timezone": "Asia/Kolkata"})

    assert response.json() == {"id": a, "name": "A", "timezone": "Asia/Kolkata"}
    assert (await omar.get("/me")).json()["workspaces"][0]["timezone"] == "Asia/Kolkata"


async def test_unknown_timezone(people: People) -> None:
    omar = people("Omar")
    a = await omar.new_workspace()

    response = await omar.patch(f"/workspaces/{a}", {"timezone": "Mars/Base"})

    assert response.status_code == 422
    assert "timezone" in response.json()["fields"]


async def test_salesperson_cant_change_the_settings(people: People) -> None:
    omar, sara = people("Omar"), people("Sara")
    a = await omar.new_workspace()
    await add_member(a, sara)

    response = await sara.patch(f"/workspaces/{a}", {"name": "Mine"})

    assert response.status_code == 403
    assert response.json()["permission"] == "owner"


async def test_other_business(people: People) -> None:
    omar, bilal = people("Omar"), people("Bilal")
    await omar.new_workspace("A")
    b = await bilal.new_workspace("B")

    other = await omar.patch(f"/workspaces/{b}", {"name": "Mine"})
    unknown = await omar.patch(f"/workspaces/{uuid4()}", {"name": "Mine"})

    # The same answer, so nobody learns that B exists.
    assert other.status_code == unknown.status_code == 404
    assert other.json() == unknown.json()


async def test_removed_member_is_not_found(people: People, session: AsyncSession) -> None:
    omar, sara = people("Omar"), people("Sara")
    a = await omar.new_workspace()
    member_id = await add_member(a, sara)
    (await session.get_one(Membership, member_id)).status = "removed"
    await session.commit()

    assert (await sara.patch(f"/workspaces/{a}", {"name": "Mine"})).status_code == 404
    assert (await sara.get("/me")).json()["workspaces"] == []


async def test_first_request_saves_the_user_once(people: People, session: AsyncSession) -> None:
    omar = people("Omar", google=False)

    answers = await asyncio.gather(*(omar.get("/me") for _ in range(5)))

    assert {answer.status_code for answer in answers} == {200}
    [user] = await session.scalars(select(User))
    assert (user.id, user.email, user.email_verified_at) == (omar.id, "omar@example.com", None)


async def test_unverified(people: People) -> None:
    omar = people("Omar", google=False)
    await omar.new_workspace()

    assert (await omar.get("/me")).json()["user"]["email_verified"] is False


async def test_google_counts_as_verified(people: People) -> None:
    assert (await people("Omar").get("/me")).json()["user"]["email_verified"] is True


async def test_expired_token(client: httpx.AsyncClient, people: People) -> None:
    expired = make_token(people("Omar").identity, timedelta(seconds=-1))

    response = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {expired}"})

    assert response.status_code == 401


async def test_forged_token(client: httpx.AsyncClient, people: People) -> None:
    head, body, _ = make_token(people("Omar").identity).split(".")

    response = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {head}.{body}.x"})

    assert response.status_code == 401


async def test_return_after_30_days(people: People) -> None:
    """The login of the test stand-in lasts a year; Supabase renews its own (no time limit)."""
    omar = people("Omar")
    token = make_token(omar.identity, timedelta(days=365) - timedelta(days=30))
    response = await omar.client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200

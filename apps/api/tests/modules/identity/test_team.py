"""Scenarios: business/team, and the rest of business/permissions."""

import asyncio
import re
from collections.abc import Callable
from uuid import UUID

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.identity.models import Invite, Membership
from app.modules.plans.service import set_limits
from tests.fakes import FakeEmail
from tests.helpers import eventually
from tests.people import Person, add_member

People = Callable[..., Person]
STANDARD = ["chats.view_history", "chats.reply", "contacts.view_phone"]


@pytest.fixture
def omar(people: People) -> Person:
    return people("Omar")


@pytest.fixture
def sara(people: People) -> Person:
    return people("Sara")


@pytest.fixture
async def a(omar: Person) -> str:
    return await omar.new_workspace("Al Noor")


async def team(owner: Person, workspace_id: str) -> dict:
    return (await owner.get(f"/workspaces/{workspace_id}/members")).json()


async def invited(owner: Person, workspace_id: str, emails: FakeEmail, email: str, **more) -> str:
    """Invites someone and returns the token of the emailed link."""
    before = len(emails.sent)
    response = await owner.post(f"/workspaces/{workspace_id}/invites", {"email": email, **more})
    assert response.status_code == 201, response.text
    await eventually(lambda: len(emails.sent) > before)
    return token_in(emails)


def token_in(emails: FakeEmail) -> str:
    return re.search(r"/invite/(\S+)", emails.sent[-1][2])[1]


@pytest.fixture
def sends_emails(workers: None, emails: FakeEmail) -> FakeEmail:
    return emails


async def test_invite(omar: Person, a: str, sends_emails: FakeEmail) -> None:
    response = await omar.post(f"/workspaces/{a}/invites", {"email": "Sara@X.ae"})

    assert response.status_code == 201
    listed = await team(omar, a)
    assert listed["invites"] == [response.json()]
    assert listed["invites"][0]["email"] == "sara@x.ae"
    assert listed["invites"][0]["status"] == "pending"
    assert listed["seats"] == {"used": 2, "limit": 20}
    await eventually(lambda: len(sends_emails.sent) == 1)
    to, subject, body = sends_emails.sent[0]
    assert (to, subject) == ("sara@x.ae", "Join Al Noor")
    assert "http://localhost:3000/invite/" in body


async def test_invite_twice_sends_a_new_link(omar: Person, a: str, sends_emails: FakeEmail) -> None:
    first = await invited(omar, a, sends_emails, "sara@x.ae")
    second = await invited(omar, a, sends_emails, "sara@x.ae")

    assert first != second
    assert len((await team(omar, a))["invites"]) == 1


async def test_email_not_sent(omar: Person, a: str, sends_emails: FakeEmail) -> None:
    sends_emails.failures = 3

    await omar.post(f"/workspaces/{a}/invites", {"email": "sara@x.ae"})

    async def marked() -> bool:
        return (await team(omar, a))["invites"][0]["email_failed"]

    await eventually(marked)
    # Resend works again and removes the mark.
    invite_id = (await team(omar, a))["invites"][0]["id"]
    resent = await omar.post(f"/workspaces/{a}/invites/{invite_id}/resend")
    assert resent.json()["email_failed"] is False
    await eventually(lambda: len(sends_emails.sent) == 1)


async def test_email_sent_on_the_second_try(omar: Person, a: str, sends_emails: FakeEmail) -> None:
    sends_emails.failures = 1

    await invited(omar, a, sends_emails, "sara@x.ae")

    assert (await team(omar, a))["invites"][0]["email_failed"] is False


async def test_the_token_is_stored_nowhere(
    omar: Person, a: str, sends_emails: FakeEmail, session: AsyncSession
) -> None:
    token = await invited(omar, a, sends_emails, "sara@x.ae")

    invite = await session.scalar(select(Invite))
    assert token not in invite.token_hash
    jobs = await session.scalar(text("SELECT string_agg(args::text, ' ') FROM procrastinate_jobs"))
    assert token not in jobs


async def test_seats_full(
    omar: Person, a: str, session: AsyncSession, sends_emails: FakeEmail
) -> None:
    await set_limits(session, UUID(a), {"members": 1}, set_by=None)
    await session.commit()

    response = await omar.post(f"/workspaces/{a}/invites", {"email": "sara@x.ae"})

    assert response.status_code == 403
    assert response.json() == {
        "error": "limit_reached",
        "message": "You've reached 1 team member. Remove a member, or contact us to add more.",
        "limit": 1,
        "used": 1,
    }
    await asyncio.sleep(0.2)
    assert sends_emails.sent == []


async def test_waiting_invites_take_a_seat(omar: Person, a: str, session: AsyncSession) -> None:
    await set_limits(session, UUID(a), {"members": 2}, set_by=None)
    await session.commit()

    first = await omar.post(f"/workspaces/{a}/invites", {"email": "sara@x.ae"})
    second = await omar.post(f"/workspaces/{a}/invites", {"email": "ali@x.ae"})

    assert (first.status_code, second.status_code) == (201, 403)
    assert second.json()["message"].startswith("You've reached 2 team members.")


async def test_two_invites_for_the_last_seat(omar: Person, a: str, session: AsyncSession) -> None:
    await set_limits(session, UUID(a), {"members": 2}, set_by=None)
    await session.commit()

    answers = await asyncio.gather(
        *(omar.post(f"/workspaces/{a}/invites", {"email": f"{n}@x.ae"}) for n in "ab")
    )

    assert sorted(answer.status_code for answer in answers) == [201, 403]


async def test_resend(omar: Person, a: str, people: People, sends_emails: FakeEmail) -> None:
    old = await invited(omar, a, sends_emails, "sara@example.com")
    invite_id = (await team(omar, a))["invites"][0]["id"]

    assert (await omar.post(f"/workspaces/{a}/invites/{invite_id}/resend")).status_code == 200
    await eventually(lambda: len(sends_emails.sent) == 2)
    new = token_in(sends_emails)

    sara = people("Sara")
    assert (await sara.post(f"/invites/{old}/accept")).status_code == 410
    assert (await sara.post(f"/invites/{new}/accept")).status_code == 200


async def test_the_old_link_stops_before_the_new_email_is_out(
    omar: Person, a: str, people: People, emails: FakeEmail
) -> None:
    from tests.conftest import running_workers

    async with running_workers():
        old = await invited(omar, a, emails, "sara@example.com")
    invite_id = (await team(omar, a))["invites"][0]["id"]

    await omar.post(f"/workspaces/{a}/invites/{invite_id}/resend")

    assert (await people("Sara").post(f"/invites/{old}/accept")).status_code == 410


async def test_cancelled_or_expired(
    omar: Person, a: str, people: People, sends_emails: FakeEmail
) -> None:
    token = await invited(omar, a, sends_emails, "sara@example.com")
    invite_id = (await team(omar, a))["invites"][0]["id"]

    assert (await omar.delete(f"/workspaces/{a}/invites/{invite_id}")).status_code == 204

    assert (await team(omar, a))["invites"] == []
    for response in (
        await omar.client.get(f"/api/v1/invites/{token}"),
        await people("Sara").post(f"/invites/{token}/accept"),
    ):
        assert response.status_code == 410
        assert response.json() == {
            "error": "invite_invalid",
            "message": "This invitation is no longer valid. Ask your admin for a new one.",
        }


async def test_expired(
    omar: Person, a: str, people: People, sends_emails: FakeEmail, session: AsyncSession
) -> None:
    token = await invited(omar, a, sends_emails, "sara@example.com")
    days = await session.scalar(
        text("SELECT extract(day FROM expires_at - created_at + interval '1 minute') FROM invites")
    )
    assert days == 7
    await session.execute(text("UPDATE invites SET expires_at = now()"))
    await session.commit()

    assert (await people("Sara").post(f"/invites/{token}/accept")).status_code == 410
    # An expired invite doesn't hold a seat, and can be sent again.
    listed = await team(omar, a)
    assert listed["seats"]["used"] == 1
    invite_id = listed["invites"][0]["id"]
    assert (await omar.post(f"/workspaces/{a}/invites/{invite_id}/resend")).status_code == 200
    assert (await team(omar, a))["seats"]["used"] == 2


async def test_unknown_link(omar: Person) -> None:
    assert (await omar.client.get("/api/v1/invites/nonsense")).status_code == 410


async def test_preview_works_without_login(omar: Person, a: str, sends_emails: FakeEmail) -> None:
    token = await invited(omar, a, sends_emails, "sara@example.com")

    response = await omar.client.get(f"/api/v1/invites/{token}")

    assert response.json() == {"workspace_name": "Al Noor", "email": "sara@example.com"}


async def test_accepted(omar: Person, a: str, sara: Person, sends_emails: FakeEmail) -> None:
    keys = ["chats.reply", "contacts.export"]
    token = await invited(omar, a, sends_emails, "sara@example.com", permissions=keys)

    response = await sara.post(f"/invites/{token}/accept")

    assert response.json() == {"id": a, "name": "Al Noor", "role": "sales"}
    [workspace] = (await sara.get("/me")).json()["workspaces"]
    assert workspace["permissions"] == keys
    listed = await team(omar, a)
    assert [m["name"] for m in listed["members"]] == ["Omar", "Sara"]
    assert listed["invites"] == []
    assert (await sara.post(f"/invites/{token}/accept")).status_code == 410  # once


async def test_defaults(omar: Person, a: str, sara: Person, sends_emails: FakeEmail) -> None:
    token = await invited(omar, a, sends_emails, "sara@example.com")
    await sara.post(f"/invites/{token}/accept")

    # R1, R2, R4
    assert (await sara.get("/me")).json()["workspaces"][0]["permissions"] == STANDARD


async def test_wrong_account(omar: Person, a: str, people: People, sends_emails: FakeEmail) -> None:
    token = await invited(omar, a, sends_emails, "sara@example.com")
    ali = people("Ali")

    response = await ali.post(f"/invites/{token}/accept")

    assert response.status_code == 409
    assert response.json() == {
        "error": "email_mismatch",
        "message": "You're signing in as ali@example.com, but this invite is for "
        "sara@example.com. Sign in with sara@example.com.",
    }
    assert (await ali.get("/me")).json()["workspaces"] == []


async def test_accept_needs_google(
    omar: Person, a: str, people: People, sends_emails: FakeEmail
) -> None:
    """Anyone can sign up as sara@example.com with a password; only Google proves it."""
    token = await invited(omar, a, sends_emails, "sara@example.com")

    response = await people("Sara", google=False).post(f"/invites/{token}/accept")

    assert response.status_code == 403
    assert response.json()["error"] == "google_required"


async def test_already_a_member(omar: Person, a: str, sara: Person) -> None:
    await add_member(a, sara)

    response = await omar.post(f"/workspaces/{a}/invites", {"email": "sara@example.com"})

    assert response.status_code == 409
    assert response.json()["error"] == "already_member"


async def test_invite_a_removed_member(omar: Person, a: str, sara: Person) -> None:
    member_id = await add_member(a, sara)
    await omar.delete(f"/workspaces/{a}/members/{member_id}")

    response = await omar.post(f"/workspaces/{a}/invites", {"email": "sara@example.com"})

    assert response.status_code == 409
    assert response.json()["error"] == "member_removed"
    assert response.json()["member_id"] == str(member_id)


async def test_names_for_the_team(omar: Person, a: str, sara: Person, people: People) -> None:
    sara_id = await add_member(a, sara)
    ali_id = await add_member(a, people("Ali"))
    await omar.delete(f"/workspaces/{a}/members/{ali_id}")

    names = (await sara.get(f"/workspaces/{a}/members/names")).json()["items"]

    assert [person["name"] for person in names] == ["Omar", "Sara"]
    assert names[1] == {"id": str(sara_id), "name": "Sara"}


async def test_only_the_owner_sees_the_team(omar: Person, a: str, sara: Person) -> None:
    await add_member(a, sara)

    assert (await sara.get(f"/workspaces/{a}/members")).status_code == 403
    assert (await sara.post(f"/workspaces/{a}/invites", {"email": "x@x.ae"})).status_code == 403


async def test_one_of_five(omar: Person, a: str, people: People) -> None:
    sales = [people(f"P{n}") for n in range(5)]
    ids = [await add_member(a, one) for one in sales]

    response = await omar.patch(
        f"/workspaces/{a}/members/{ids[2]}", {"permissions": [*STANDARD, "dashboard.view"]}
    )

    assert response.json()["permissions"] == [*STANDARD, "dashboard.view"]
    having = [
        "dashboard.view" in (await one.get("/me")).json()["workspaces"][0]["permissions"]
        for one in sales
    ]
    assert having == [False, False, True, False, False]


async def test_works_at_once(omar: Person, a: str, sara: Person) -> None:
    member_id = await add_member(a, sara, [])
    assert (await sara.get("/me")).json()["workspaces"][0]["permissions"] == []

    await omar.patch(f"/workspaces/{a}/members/{member_id}", {"permissions": ["chats.reply"]})

    # The same login token as before.
    assert (await sara.get("/me")).json()["workspaces"][0]["permissions"] == ["chats.reply"]


async def test_unknown_permission(omar: Person, a: str, sara: Person) -> None:
    member_id = await add_member(a, sara)

    response = await omar.patch(f"/workspaces/{a}/members/{member_id}", {"permissions": ["all"]})

    assert response.status_code == 422


async def test_remove(omar: Person, a: str, sara: Person) -> None:
    member_id = await add_member(a, sara)

    assert (await omar.delete(f"/workspaces/{a}/members/{member_id}")).status_code == 204

    assert (await sara.get(f"/workspaces/{a}/members/names")).status_code == 404
    [_, removed] = (await team(omar, a))["members"]
    assert (removed["id"], removed["status"]) == (str(member_id), "removed")
    assert (await team(omar, a))["seats"]["used"] == 1


async def test_restore(omar: Person, a: str, sara: Person) -> None:
    member_id = await add_member(a, sara, ["contacts.export"])
    await omar.delete(f"/workspaces/{a}/members/{member_id}")

    response = await omar.post(f"/workspaces/{a}/members/{member_id}/restore")

    assert (response.json()["status"], response.json()["permissions"]) == (
        "active",
        ["contacts.export"],
    )
    assert (await sara.get(f"/workspaces/{a}/members/names")).status_code == 200


async def test_restore_needs_a_seat(
    omar: Person, a: str, sara: Person, session: AsyncSession
) -> None:
    member_id = await add_member(a, sara)
    await omar.delete(f"/workspaces/{a}/members/{member_id}")
    await set_limits(session, UUID(a), {"members": 1}, set_by=None)
    await session.commit()

    response = await omar.post(f"/workspaces/{a}/members/{member_id}/restore")

    assert response.json()["error"] == "limit_reached"


async def test_owner_cant_be_removed(omar: Person, a: str) -> None:
    owner_id = (await team(omar, a))["members"][0]["id"]

    removed = await omar.delete(f"/workspaces/{a}/members/{owner_id}")
    changed = await omar.patch(f"/workspaces/{a}/members/{owner_id}", {"permissions": []})

    assert removed.status_code == changed.status_code == 409
    assert removed.json()["error"] == "owner_protected"
    assert len((await team(omar, a))["members"][0]["permissions"]) == 13


async def test_last_active(omar: Person, a: str, sara: Person) -> None:
    await add_member(a, sara)
    assert (await team(omar, a))["members"][1]["last_active_at"] is None

    await sara.get(f"/workspaces/{a}/members/names")

    assert (await team(omar, a))["members"][1]["last_active_at"] is not None


async def test_member_of_another_business(
    omar: Person, a: str, people: People, sara: Person, session: AsyncSession
) -> None:
    bilal = people("Bilal")
    b = await bilal.new_workspace("B")
    sara_in_b = await add_member(b, sara)
    invite = await bilal.post(f"/workspaces/{b}/invites", {"email": "ali@x.ae"})
    invite_in_b = invite.json()["id"]

    path = f"/workspaces/{a}"
    answers = [
        await omar.delete(f"{path}/members/{sara_in_b}"),
        await omar.patch(f"{path}/members/{sara_in_b}", {"permissions": []}),
        await omar.post(f"{path}/members/{sara_in_b}/restore"),
        await omar.delete(f"{path}/invites/{invite_in_b}"),
        await omar.post(f"{path}/invites/{invite_in_b}/resend"),
    ]

    assert {answer.status_code for answer in answers} == {404}
    unchanged = await session.get_one(Membership, sara_in_b)
    assert (unchanged.status, unchanged.permissions) == ("active", STANDARD)
    assert (await session.get_one(Invite, UUID(invite_in_b))).status == "pending"

"""The test login follows the rules of the real one (signup and login scenarios)."""

import re

import httpx
import pytest
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.identity.models import User
from app.modules.local_login.models import LocalAccount
from tests.fakes import FakeEmail

BASE = "/api/v1/local-login"
SARA = {"name": "Sara", "email": "Sara@Example.com", "password": "12345678"}


async def me(client: httpx.AsyncClient, login: httpx.Response) -> dict:
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    return (await client.get("/api/v1/me", headers=headers)).json()["user"]


def token_in(emails: FakeEmail) -> str:
    return re.search(r"token=(\S+)", emails.sent[-1][2])[1]


async def test_email_signup(client: httpx.AsyncClient, emails: FakeEmail) -> None:
    signed_up = await client.post(f"{BASE}/sign-up", json=SARA)

    assert signed_up.status_code == 201
    user = await me(client, signed_up)
    assert (user["name"], user["email"], user["email_verified"]) == (
        "Sara",
        "sara@example.com",
        False,
    )
    assert emails.sent[0][:2] == ("sara@example.com", "Verify your email")


async def test_verified_by_the_link(client: httpx.AsyncClient, emails: FakeEmail) -> None:
    signed_up = await client.post(f"{BASE}/sign-up", json=SARA)

    opened = await client.get(f"{BASE}/verify", params={"token": token_in(emails)})

    assert opened.status_code == 307
    assert opened.headers["location"].startswith("http://localhost:3000/#local_login=")
    token = opened.headers["location"].split("=", 1)[1]
    answer = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert answer.json()["user"]["email_verified"] is True
    # Now also for the login that was already open.
    assert (await me(client, signed_up))["email_verified"] is True


async def test_short_password(client: httpx.AsyncClient, session: AsyncSession) -> None:
    response = await client.post(f"{BASE}/sign-up", json=SARA | {"password": "1234567"})

    assert response.status_code == 422
    assert response.json()["fields"] == {"password": "Use at least 8 characters."}
    assert await session.scalar(select(func.count()).select_from(LocalAccount)) == 0


async def test_email_already_has_an_account(client: httpx.AsyncClient) -> None:
    await client.post(f"{BASE}/sign-up", json=SARA)

    response = await client.post(f"{BASE}/sign-up", json=SARA)

    assert response.status_code == 409
    assert response.json()["message"] == "This email already has an account. Log in."


async def test_same_email(client: httpx.AsyncClient, session: AsyncSession) -> None:
    password = await me(client, await client.post(f"{BASE}/sign-up", json=SARA))
    google = await me(client, await client.post(f"{BASE}/google", json={"email": SARA["email"]}))

    assert password["id"] == google["id"]
    assert await session.scalar(select(func.count()).select_from(User)) == 1


async def test_log_in(client: httpx.AsyncClient) -> None:
    await client.post(f"{BASE}/sign-up", json=SARA)

    response = await client.post(f"{BASE}/log-in", json=SARA)

    assert (await me(client, response))["email"] == "sara@example.com"


@pytest.mark.parametrize("change", [{"password": "wrong-one"}, {"email": "nobody@example.com"}])
async def test_wrong_password(client: httpx.AsyncClient, change: dict) -> None:
    await client.post(f"{BASE}/sign-up", json=SARA)

    response = await client.post(f"{BASE}/log-in", json=SARA | change)

    assert response.status_code == 401
    assert response.json()["message"] == "Email or password is incorrect."
    assert "access_token" not in response.json()


async def test_new_google_user(client: httpx.AsyncClient, emails: FakeEmail) -> None:
    login = await client.post(f"{BASE}/google", json={"email": SARA["email"]})

    user = await me(client, login)
    assert (user["email"], user["email_verified"]) == ("sara@example.com", True)
    assert emails.sent == [], "nothing to verify"


async def test_google_account_has_no_password(client: httpx.AsyncClient) -> None:
    await client.post(f"{BASE}/google", json={"email": SARA["email"]})

    assert (await client.post(f"{BASE}/log-in", json=SARA)).status_code == 401


async def test_open_as_someone(client: httpx.AsyncClient) -> None:
    opened = await client.get(f"{BASE}/as", params={"email": "omar@example.com"})

    token = opened.headers["location"].removeprefix("http://localhost:3000/#local_login=")
    answer = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert answer.json()["user"]["email"] == "omar@example.com"


async def test_password_reset(client: httpx.AsyncClient, emails: FakeEmail) -> None:
    await client.post(f"{BASE}/sign-up", json=SARA)
    await client.post(f"{BASE}/reset-email", json={"email": SARA["email"]})
    new = {"token": token_in(emails), "password": "new-password"}

    assert (await client.post(f"{BASE}/reset-password", json=new)).status_code == 200

    assert (await client.post(f"{BASE}/log-in", json=SARA)).status_code == 401
    login = await client.post(f"{BASE}/log-in", json=SARA | {"password": "new-password"})
    assert login.status_code == 200


async def test_unknown_email(client: httpx.AsyncClient, emails: FakeEmail) -> None:
    known = await client.post(f"{BASE}/reset-email", json={"email": "nobody@example.com"})

    assert (known.status_code, known.content) == (204, b"")
    assert emails.sent == []


async def test_expired_link(
    client: httpx.AsyncClient, emails: FakeEmail, session: AsyncSession
) -> None:
    await client.post(f"{BASE}/sign-up", json=SARA)
    await client.post(f"{BASE}/reset-email", json={"email": SARA["email"]})
    new = {"token": token_in(emails), "password": "new-password"}
    await session.execute(text("UPDATE local_login_links SET expires_at = now()"))
    await session.commit()

    response = await client.post(f"{BASE}/reset-password", json=new)

    assert response.status_code == 410
    assert response.json()["message"] == "This link is no longer valid. Send a new link."


async def test_used_link(client: httpx.AsyncClient, emails: FakeEmail) -> None:
    await client.post(f"{BASE}/sign-up", json=SARA)
    await client.post(f"{BASE}/reset-email", json={"email": SARA["email"]})
    new = {"token": token_in(emails), "password": "new-password"}
    await client.post(f"{BASE}/reset-password", json=new)

    assert (await client.post(f"{BASE}/reset-password", json=new)).status_code == 410

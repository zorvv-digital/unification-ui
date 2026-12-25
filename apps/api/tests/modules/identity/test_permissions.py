"""Scenarios: business/permissions."""

from collections.abc import Callable
from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.errors import add_error_handlers
from app.modules.identity.access import STANDARD_PERMISSIONS, Access, allowed_to
from tests.people import Person, add_member, person

People = Callable[..., Person]

# A small app with one protected call, so these tests don't depend on a feature.
probe = FastAPI()
add_error_handlers(probe)


@probe.get("/api/v1/workspaces/{wid}/export")
async def export(access: Annotated[Access, Depends(allowed_to("contacts.export"))]) -> str:
    return access.workspace.name


@pytest.fixture
async def probe_people() -> People:
    async with AsyncClient(transport=ASGITransport(probe), base_url="http://test") as client:
        yield lambda name: person(client, name)


def test_defaults() -> None:
    # R1, R2, R4
    assert STANDARD_PERMISSIONS == ["chats.view_history", "chats.reply", "contacts.view_phone"]


async def test_denied(people: People, probe_people: People) -> None:
    a = await people("Omar").new_workspace()
    sara = probe_people("Sara")
    await add_member(a, sara)

    response = await sara.get(f"/workspaces/{a}/export")

    assert response.status_code == 403
    assert response.json() == {
        "error": "forbidden",
        "message": "You don't have permission to do this. Ask your admin.",
        "permission": "contacts.export",
    }


async def test_owner(people: People, probe_people: People) -> None:
    omar = people("Omar")
    a = await omar.new_workspace("A")
    omar.client = probe_people("x").client

    assert (await omar.get(f"/workspaces/{a}/export")).json() == "A"


async def test_two_businesses(people: People, probe_people: People) -> None:
    a = await people("Omar").new_workspace("A")
    b = await people("Bilal").new_workspace("B")
    sara = probe_people("Sara")
    await add_member(a, sara, ["contacts.export"])
    await add_member(b, sara, [])

    assert (await sara.get(f"/workspaces/{a}/export")).status_code == 200
    assert (await sara.get(f"/workspaces/{b}/export")).status_code == 403

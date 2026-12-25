"""Logged-in people for tests: `omar = person("Omar")`, then `await omar.get("/me")`."""

from dataclasses import dataclass
from typing import Any
from uuid import UUID, uuid4

import httpx

from app.adapters.local.auth import make_token
from app.core.db import get_sessionmaker
from app.modules.identity.access import STANDARD_PERMISSIONS
from app.modules.identity.models import Membership, User
from app.ports.auth import Identity


@dataclass
class Person:
    client: httpx.AsyncClient
    identity: Identity

    @property
    def id(self) -> UUID:
        return self.identity.id

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {make_token(self.identity)}"}

    async def call(self, method: str, path: str, **options: Any) -> httpx.Response:
        return await self.client.request(method, f"/api/v1{path}", headers=self.headers, **options)

    async def get(self, path: str, **query: Any) -> httpx.Response:
        return await self.call("GET", path, params=query)

    async def post(self, path: str, json: Any = None, **options: Any) -> httpx.Response:
        return await self.call("POST", path, json=json, **options)

    async def put(self, path: str, json: Any = None) -> httpx.Response:
        return await self.call("PUT", path, json=json)

    async def patch(self, path: str, json: Any = None) -> httpx.Response:
        return await self.call("PATCH", path, json=json)

    async def delete(self, path: str) -> httpx.Response:
        return await self.call("DELETE", path)

    async def new_workspace(self, name: str = "Test Perfumes") -> str:
        """Creates a business and returns its id."""
        response = await self.post("/workspaces", {"name": name, "accepted_terms": True})
        assert response.status_code == 201, response.text
        return response.json()["id"]


def person(client: httpx.AsyncClient, name: str, *, google: bool = True) -> Person:
    identity = Identity(
        id=uuid4(),
        email=f"{name.lower()}@example.com",
        name=name,
        email_verified=google,
        signed_in_with_google=google,
    )
    return Person(client, identity)


async def add_member(workspace_id: str, who: Person, permissions: list[str] | None = None) -> UUID:
    """Puts someone in a business without the invite. Returns the member id."""
    async with get_sessionmaker()() as session:
        if not await session.get(User, who.id):
            session.add(User(id=who.id, email=who.identity.email, name=who.identity.name))
            await session.flush()
        membership = Membership(
            workspace_id=UUID(workspace_id),
            user_id=who.id,
            role="sales",
            permissions=STANDARD_PERMISSIONS if permissions is None else permissions,
        )
        session.add(membership)
        await session.commit()
        return membership.id

"""A pretend Meta for tests: answers HTTP calls, and never lets one out to the internet."""

import base64
import hashlib
import hmac
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx
import pytest
from pydantic import SecretStr
from sqlalchemy import select

from app.adapters import registry
from app.adapters.meta.client import MetaClient
from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.core.secrets import encrypt
from app.modules.channels.models import ChannelAccount, WebhookEvent
from app.modules.inbox.jobs import process_event

Answer = dict[str, Any] | httpx.Response | Exception | Callable[[httpx.Request], Any]


def refusal(code: int, subcode: int | None = None, status: int = 400) -> httpx.Response:
    error = {"message": "No", "code": code, "error_subcode": subcode}
    return httpx.Response(status, json={"error": error})


@dataclass
class PretendMeta:
    """`meta.answers["POST /v27.0/1/messages"] = {...}`; a list gives one answer per call."""

    answers: dict[str, Answer | list[Answer]] = field(default_factory=dict)
    calls: list[httpx.Request] = field(default_factory=list)

    def _answer(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(request)
        key = f"{request.method} {request.url.path}"
        assert key in self.answers, f"Unexpected call: {key}"
        answer = self.answers[key]
        if isinstance(answer, list):
            answer = answer.pop(0)
        if isinstance(answer, Exception):
            raise answer
        if callable(answer):
            answer = answer(request)
        return answer if isinstance(answer, httpx.Response) else httpx.Response(200, json=answer)

    @property
    def client(self) -> MetaClient:
        return MetaClient(
            "v27.0", retries=2, timeout=1, transport=httpx.MockTransport(self._answer)
        )

    @property
    def paths(self) -> list[str]:
        return [f"{call.method} {call.url.path}" for call in self.calls]

    def body(self, number: int = -1) -> dict[str, Any]:
        return json.loads(self.calls[number].content)


FIXTURES = Path(__file__).parent / "fixtures/meta"


def sample(name: str) -> dict[str, Any]:
    """A webhook as Meta sends it."""
    return json.loads((FIXTURES / f"{name}.json").read_text())


SETTINGS = {
    "channel_provider": "meta",
    "meta_app_id": "1234567890",
    "meta_app_secret": SecretStr("app-secret"),
    "meta_webhook_verify_token": SecretStr("verify-me"),
    "meta_wa_config_id": "456",
    "meta_fb_login_config_id": "789",
    "instagram_app_id": "555666",
    "instagram_app_secret": SecretStr("instagram-secret"),
}


def use_meta(monkeypatch: pytest.MonkeyPatch) -> PretendMeta:
    """The real adapters, talking to a pretend Meta."""
    meta = PretendMeta()
    for name, value in SETTINGS.items():
        monkeypatch.setattr(get_settings(), name, value)
    monkeypatch.setattr(registry, "get_meta_client", lambda: meta.client)
    registry.get_channel.cache_clear()
    registry.get_connector.cache_clear()
    return meta


def signed(body: bytes, secret: str = "app-secret") -> dict[str, str]:
    return {"X-Hub-Signature-256": f"sha256={hmac.digest(secret.encode(), body, 'sha256').hex()}"}


def signed_request(secret: str, data: object) -> str:
    def encode(raw: bytes) -> str:
        return base64.urlsafe_b64encode(raw).decode().rstrip("=")

    payload = encode(json.dumps(data).encode())
    return f"{encode(hmac.digest(secret.encode(), payload.encode(), 'sha256'))}.{payload}"


async def deliver(client: httpx.AsyncClient, payload: dict[str, Any]) -> WebhookEvent:
    """Meta calls our address, then the job runs. Gives the stored row."""
    body = json.dumps(payload).encode()
    response = await client.post("/webhooks/meta", content=body, headers=signed(body))
    assert response.status_code == 200, response.text
    async with get_sessionmaker()() as session:
        find = select(WebhookEvent).where(
            WebhookEvent.body_sha256 == hashlib.sha256(body).hexdigest()
        )
        event = await session.scalar(find)
        try:
            await process_event(str(event.id))
        finally:
            await session.refresh(event)
        return event


async def connected(wid: str, type: str, external_id: str, **values: Any) -> ChannelAccount:
    """A connected account, as after the connect flow."""
    async with get_sessionmaker()() as session:
        account = ChannelAccount(
            workspace_id=UUID(wid),
            type=type,
            external_id=external_id,
            display_name="Al Noor Mobiles",
            token_encrypted=encrypt("token"),
            **values,
        )
        session.add(account)
        await session.commit()
        return account

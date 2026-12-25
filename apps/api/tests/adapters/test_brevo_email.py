import json

import httpx
import pytest

from app.adapters.brevo.email import BrevoEmail


async def test_email_is_sent_through_brevo() -> None:
    requests: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(201, json={"messageId": "1"})

    sender = BrevoEmail("key", "hello@example.com", httpx.MockTransport(answer))
    await sender.send("sara@example.com", "Join", "Open this link")

    assert str(requests[0].url) == "https://api.brevo.com/v3/smtp/email"
    assert requests[0].headers["api-key"] == "key"
    assert json.loads(requests[0].content) == {
        "sender": {"email": "hello@example.com"},
        "to": [{"email": "sara@example.com"}],
        "subject": "Join",
        "textContent": "Open this link",
    }


async def test_refused_email_raises() -> None:
    sender = BrevoEmail("key", "a@b.c", httpx.MockTransport(lambda _: httpx.Response(500)))
    with pytest.raises(httpx.HTTPStatusError):
        await sender.send("sara@example.com", "Join", "Open this link")

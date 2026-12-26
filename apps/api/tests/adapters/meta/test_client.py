import logging

import httpx
import pytest

from app.core.logging import HideSecrets
from app.ports import channel
from tests.meta import PretendMeta, refusal

URL = "https://graph.facebook.com/v27.0/1"


@pytest.mark.parametrize(
    ("code", "subcode", "error"),
    [
        (190, None, channel.TokenInvalid),
        (190, 463, channel.TokenInvalid),
        (131047, None, channel.WindowClosed),
        (10, 2018278, channel.WindowClosed),
        (10, 2534022, channel.WindowClosed),
        (131026, None, channel.RecipientInvalid),
        (551, None, channel.RecipientInvalid),
        (100, 2018001, channel.RecipientInvalid),
        (130429, None, channel.RateLimited),
        (613, None, channel.RateLimited),
        (131016, None, channel.ChannelUnavailable),
        (10, None, channel.PermissionMissing),
        (200, None, channel.PermissionMissing),
        (100, None, channel.MetaError),
        (131048, None, channel.MetaError),  # reported as spam: trying again makes it worse
    ],
)
async def test_errors_of_meta(code: int, subcode: int | None, error: type) -> None:
    meta = PretendMeta({"POST /v27.0/1": refusal(code, subcode)})
    with pytest.raises(channel.ChannelError) as raised:
        await meta.client.send(URL, "token", {})
    assert raised.type is error


async def test_two_more_tries_when_meta_is_down() -> None:
    down = httpx.Response(503)
    meta = PretendMeta({"GET /v27.0/1": [down, httpx.ReadTimeout("slow"), {"id": "1"}]})
    assert await meta.client.get(URL, "token") == {"id": "1"}
    meta = PretendMeta({"GET /v27.0/1": [down, down, down]})
    with pytest.raises(channel.ChannelUnavailable):
        await meta.client.get(URL, "token")
    assert len(meta.calls) == 3


async def test_a_refusal_is_not_tried_again() -> None:
    meta = PretendMeta({"GET /v27.0/1": refusal(100)})
    with pytest.raises(channel.MetaError):
        await meta.client.get(URL, "token")
    assert len(meta.calls) == 1


async def test_a_message_without_an_answer_is_never_sent_again() -> None:
    """It may have arrived. Only a connection that never opened is safe to try again."""
    meta = PretendMeta({"POST /v27.0/1": httpx.ReadTimeout("slow")})
    with pytest.raises(httpx.ReadTimeout):
        await meta.client.send(URL, "token", {})
    assert len(meta.calls) == 1
    meta = PretendMeta({"POST /v27.0/1": httpx.ConnectError("no")})
    with pytest.raises(channel.ChannelUnavailable):
        await meta.client.send(URL, "token", {})


async def test_the_token_goes_in_the_header() -> None:
    meta = PretendMeta({"GET /v27.0/1": {}})
    await meta.client.get(URL, "secret-token", fields="id")
    assert meta.calls[0].headers["authorization"] == "Bearer secret-token"
    assert "secret-token" not in str(meta.calls[0].url)


def test_secrets_are_not_logged() -> None:
    def shown(message: str, *args: object) -> str:
        record = logging.LogRecord("x", logging.INFO, "", 0, message, args, None)
        assert HideSecrets().filter(record)
        return record.getMessage()

    url = httpx.URL("https://graph.facebook.com/oauth?client_id=5&client_secret=S1&code=S2")
    assert shown("HTTP Request: %s %d", url, 200).endswith(
        "client_id=5&client_secret=***&code=*** 200"
    )
    assert shown("GET /webhooks/meta?hub.verify_token=S3&hub.challenge=7") == (
        "GET /webhooks/meta?hub.verify_token=***&hub.challenge=7"
    )
    assert shown("Authorization: Bearer S4.x-y") == "Authorization: Bearer ***"
    assert shown("status_code=200") == "status_code=200"

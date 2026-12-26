import base64
import hashlib
import hmac
import json

import pytest

from app.adapters.meta.signature import BadSignature, is_signed, parse_signed_request

BODY = b'{"object":"page"}'


def sign(secret: str, body: bytes = BODY) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def test_valid_signature() -> None:
    assert is_signed(BODY, sign("app"), ["app", "instagram"])
    assert is_signed(BODY, sign("instagram"), ["app", "instagram"])


@pytest.mark.parametrize("header", [None, "", "sha256=", "sha256=é", "sha1=abc", sign("other")])
def test_invalid_or_missing_signature(header: str | None) -> None:
    assert not is_signed(BODY, header, ["app"])


def test_a_changed_body_is_noticed() -> None:
    assert not is_signed(BODY + b" ", sign("app"), ["app"])


def test_an_empty_secret_proves_nothing() -> None:
    assert not is_signed(BODY, sign(""), [""])


def signed_request(secret: str, data: object) -> str:
    def encode(raw: bytes) -> str:
        return base64.urlsafe_b64encode(raw).decode().rstrip("=")

    payload = encode(json.dumps(data).encode())
    return f"{encode(hmac.digest(secret.encode(), payload.encode(), 'sha256'))}.{payload}"


def test_signed_request() -> None:
    assert parse_signed_request(signed_request("app", {"user_id": "7"}), ["app"])["user_id"] == "7"


@pytest.mark.parametrize("wrong", ["", "abc", "a.b", "é.é", signed_request("other", {}), "."])
def test_wrong_signed_request(wrong: str) -> None:
    with pytest.raises(BadSignature):
        parse_signed_request(wrong, ["app"])

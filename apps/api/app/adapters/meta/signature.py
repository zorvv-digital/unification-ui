"""Proof that something really comes from Meta. The secret is the one of our app."""

import base64
import hashlib
import hmac
import json
from collections.abc import Iterable
from typing import Any


class BadSignature(Exception):
    pass


def _digests(secrets: Iterable[str], data: bytes) -> list[bytes]:
    # An empty secret would let anyone sign.
    return [hmac.digest(secret.encode(), data, hashlib.sha256) for secret in secrets if secret]


def is_signed(body: bytes, header: str | None, secrets: Iterable[str]) -> bool:
    """`header` is X-Hub-Signature-256. Instagram signs with its own secret, the others with
    the app's: any of ours is proof.
    """
    if not header or not header.startswith("sha256="):
        return False
    given = header.removeprefix("sha256=").encode()
    return any(hmac.compare_digest(d.hex().encode(), given) for d in _digests(secrets, body))


def _decode(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


def parse_signed_request(signed_request: str, secrets: Iterable[str]) -> dict[str, Any]:
    """`<signature>.<payload>`, both base64url: what Meta sends when someone removes our app."""
    signature, _, payload = signed_request.partition(".")
    try:
        given, data = _decode(signature), json.loads(_decode(payload))
    except ValueError as exc:
        raise BadSignature("Unreadable") from exc
    if not any(hmac.compare_digest(d, given) for d in _digests(secrets, payload.encode())):
        raise BadSignature("Wrong signature")
    if not isinstance(data, dict):
        raise BadSignature("Unreadable")
    return data

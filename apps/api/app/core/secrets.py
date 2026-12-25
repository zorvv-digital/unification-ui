import hashlib
import secrets


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    """We keep only this. A long random token needs no salt or slow hash."""
    return hashlib.sha256(token.encode()).hexdigest()

import base64
import hashlib
import secrets

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    """We keep only this. A long random token needs no salt or slow hash."""
    return hashlib.sha256(token.encode()).hexdigest()


class WrongKey(Exception):
    """Encrypted with another TOKEN_ENCRYPTION_KEY."""


def _fernet() -> Fernet:
    settings = get_settings()
    # Only the test channels work without a key, and they never run in production.
    key = settings.token_encryption_key.get_secret_value() or base64.urlsafe_b64encode(
        hashlib.sha256(settings.local_login_key.encode()).digest()
    )
    return Fernet(key)


def encrypt(text: str) -> bytes:
    """For what we must be able to read again, like the keys to a customer's channel."""
    return _fernet().encrypt(text.encode())


def decrypt(data: bytes) -> str:
    try:
        return _fernet().decrypt(data).decode()
    except InvalidToken:
        raise WrongKey("TOKEN_ENCRYPTION_KEY isn't the one this was saved with") from None

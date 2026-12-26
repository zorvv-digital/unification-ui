import pytest
from cryptography.fernet import Fernet
from pydantic import SecretStr

from app.core.config import get_settings
from app.core.secrets import WrongKey, decrypt, encrypt


def test_encrypt_and_decrypt() -> None:
    hidden = encrypt("token")
    assert b"token" not in hidden
    assert decrypt(hidden) == "token"


def test_wrong_key(monkeypatch: pytest.MonkeyPatch) -> None:
    hidden = encrypt("token")
    key = SecretStr(Fernet.generate_key().decode())
    monkeypatch.setattr(get_settings(), "token_encryption_key", key)
    with pytest.raises(WrongKey):
        decrypt(hidden)
    assert decrypt(encrypt("token")) == "token"

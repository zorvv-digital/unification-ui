import time
from uuid import uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from app.adapters.supabase.auth import SupabaseAuth
from app.ports.auth import InvalidToken

URL = "https://project.supabase.co"
USER_ID = uuid4()
OUR_KEY = ec.generate_private_key(ec.SECP256R1())
OTHER_KEY = ec.generate_private_key(ec.SECP256R1())


@pytest.fixture
def auth(monkeypatch: pytest.MonkeyPatch) -> SupabaseAuth:
    auth = SupabaseAuth(URL)
    public = jwt.algorithms.ECAlgorithm.to_jwk(OUR_KEY.public_key(), as_dict=True)
    keys = {"keys": [public | {"kid": "k1", "alg": "ES256", "use": "sig"}]}
    monkeypatch.setattr(auth.keys, "fetch_data", lambda: keys)
    return auth


def token(key: ec.EllipticCurvePrivateKey = OUR_KEY, **changes: object) -> str:
    claims = {
        "sub": str(USER_ID),
        "aud": "authenticated",
        "iss": f"{URL}/auth/v1",
        "exp": int(time.time()) + 60,
        "email": "Sara@Example.com",
        "user_metadata": {"full_name": "Sara", "email_verified": False},
        "amr": [{"method": "password"}],
    }
    return jwt.encode(claims | changes, key, algorithm="ES256", headers={"kid": "k1"})


async def test_valid_token(auth: SupabaseAuth) -> None:
    identity = await auth.verify(token())

    assert identity.id == USER_ID
    assert identity.email == "sara@example.com"
    assert identity.name == "Sara"
    assert not identity.email_verified
    assert not identity.signed_in_with_google


async def test_google_counts_as_verified(auth: SupabaseAuth) -> None:
    identity = await auth.verify(token(amr=[{"method": "oauth"}]))

    assert identity.email_verified
    assert identity.signed_in_with_google


@pytest.mark.parametrize(
    "wrong",
    [
        {"exp": int(time.time()) - 1},
        {"iss": "https://other.supabase.co/auth/v1"},
        {"aud": "anon"},
        {"key": OTHER_KEY},
    ],
    ids=["expired", "other project", "not a logged-in user", "forged"],
)
async def test_wrong_token(auth: SupabaseAuth, wrong: dict) -> None:
    with pytest.raises(InvalidToken):
        await auth.verify(token(**wrong))


async def test_unsigned_token(auth: SupabaseAuth) -> None:
    unsigned = jwt.encode({"sub": str(USER_ID)}, None, algorithm="none", headers={"kid": "k1"})
    with pytest.raises(InvalidToken):
        await auth.verify(unsigned)

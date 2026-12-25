"""Stand-in for Supabase login: tokens signed with a local key."""

from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt

from app.core.config import get_settings
from app.ports.auth import AuthProvider, Identity, InvalidToken

AUDIENCE = "local-login"


def make_token(identity: Identity, lifetime: timedelta = timedelta(days=365)) -> str:
    claims = asdict(identity) | {
        "id": str(identity.id),
        "aud": AUDIENCE,
        "exp": datetime.now(UTC) + lifetime,
    }
    return jwt.encode(claims, get_settings().local_login_key, algorithm="HS256")


class LocalAuth(AuthProvider):
    async def verify(self, token: str) -> Identity:
        try:
            claims = jwt.decode(
                token,
                get_settings().local_login_key,
                algorithms=["HS256"],
                audience=AUDIENCE,
                options={"require": ["exp", "aud"]},
            )
        except jwt.PyJWTError as exc:
            raise InvalidToken from exc
        return Identity(
            id=UUID(claims["id"]),
            email=claims["email"],
            name=claims["name"],
            email_verified=claims["email_verified"],
            signed_in_with_google=claims["signed_in_with_google"],
        )

"""Checks Supabase login tokens with the project's public keys, without a call per request."""

import asyncio
from uuid import UUID

import jwt

from app.ports.auth import AuthProvider, Identity, InvalidToken


class SupabaseAuth(AuthProvider):
    def __init__(self, project_url: str) -> None:
        self.issuer = f"{project_url.rstrip('/')}/auth/v1"
        # T1: keys are kept for 10 minutes.
        self.keys = jwt.PyJWKClient(f"{self.issuer}/.well-known/jwks.json", lifespan=600)

    async def verify(self, token: str) -> Identity:
        try:
            key = await asyncio.to_thread(self.keys.get_signing_key_from_jwt, token)
            claims = jwt.decode(
                token,
                key.key,
                algorithms=["ES256", "RS256"],
                audience="authenticated",
                issuer=self.issuer,
                options={"require": ["exp", "sub", "aud", "iss"]},
            )
        except jwt.PyJWKClientConnectionError:
            raise  # our problem, not a wrong token
        except jwt.PyJWTError as exc:
            raise InvalidToken from exc
        profile = claims.get("user_metadata") or {}
        # `amr` = how this session was started. Google is the only outside login we switch on.
        google = any(method.get("method") == "oauth" for method in claims.get("amr", []))
        return Identity(
            id=UUID(claims["sub"]),
            email=claims["email"].lower(),
            name=profile.get("full_name") or profile.get("name") or claims["email"].split("@")[0],
            email_verified=google or profile.get("email_verified") is True,
            signed_in_with_google=google,
        )

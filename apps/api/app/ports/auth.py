from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID


class InvalidToken(Exception):
    """Forged, expired or meant for another app."""


@dataclass(frozen=True)
class Identity:
    """What a login token proves about a person."""

    id: UUID
    email: str
    name: str
    email_verified: bool
    signed_in_with_google: bool


class AuthProvider(ABC):
    """Checks login tokens. Passwords never reach our API."""

    @abstractmethod
    async def verify(self, token: str) -> Identity:
        """Who the token belongs to; raises `InvalidToken`."""

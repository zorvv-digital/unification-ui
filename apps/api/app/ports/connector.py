from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from app.ports.channel import Account


@dataclass(frozen=True)
class WhatsAppNumber:
    id: str
    name: str
    phone: str
    quality_rating: str | None = None
    in_phone_app: bool = False


@dataclass(frozen=True)
class InstagramAccount:
    id: str
    username: str
    person_id: str
    """Meta's id of who allowed it. If they take it back, Meta names only this id."""
    token: str = field(repr=False)
    token_expires_at: datetime


@dataclass(frozen=True)
class FacebookPage:
    id: str
    name: str
    token: str = field(repr=False)
    picture_url: str | None = None


class CodeInvalid(Exception):
    """The code of a login is wrong, used or too old."""


class ChannelConnector(ABC):
    """Connects accounts of a business. Every call can raise a `ChannelError`."""

    @abstractmethod
    def web_config(self) -> dict[str, str]:
        """What the web app needs to open Meta's windows. Nothing secret."""

    # WhatsApp

    @abstractmethod
    async def whatsapp_token(self, code: str) -> str:
        """Raises `CodeInvalid`."""

    @abstractmethod
    async def whatsapp_number(self, token: str, phone_number_id: str) -> WhatsAppNumber: ...

    @abstractmethod
    async def whatsapp_numbers(self, token: str, waba_id: str) -> list[WhatsAppNumber]: ...

    @abstractmethod
    async def register_number(self, account: Account, pin: str) -> None:
        """Not for a number that stays in the phone app."""

    @abstractmethod
    async def start_import(self, account: Account, what: Literal["contacts", "history"]) -> None:
        """Phone app: Meta then sends the old chats as webhooks. Works once per connection."""

    # Instagram

    @abstractmethod
    def instagram_login_url(self, state: str) -> str: ...

    @abstractmethod
    async def instagram_account(self, code: str) -> InstagramAccount:
        """Raises `CodeInvalid`."""

    @abstractmethod
    async def refresh_instagram_token(self, token: str) -> tuple[str, datetime]:
        """The new token and when it ends."""

    # Messenger

    @abstractmethod
    async def facebook_pages(self, code: str) -> tuple[str, list[FacebookPage]]:
        """Meta's id of the person, and their Pages. Raises `CodeInvalid`."""

    # All: does Meta send us the messages of this account?

    @abstractmethod
    async def subscribe(self, account: Account) -> None: ...

    @abstractmethod
    async def is_subscribed(self, account: Account) -> bool: ...

    @abstractmethod
    async def unsubscribe(self, account: Account) -> None: ...

from datetime import UTC, datetime, timedelta
from typing import Literal

from app.ports.channel import Account
from app.ports.connector import (
    ChannelConnector,
    FacebookPage,
    InstagramAccount,
    WhatsAppNumber,
)


def _in_60_days() -> datetime:
    return datetime.now(UTC) + timedelta(days=60)


class FakeConnector(ChannelConnector):
    """Stand-in for Meta: every code works, and the code decides which account it is.

    So the same code twice is the same number, and another code is another number.
    """

    def __init__(self, instagram_callback: str) -> None:
        self.instagram_callback = instagram_callback

    def web_config(self) -> dict[str, str]:
        names = ("app_id", "graph_version", "wa_config_id", "fb_login_config_id")
        return dict.fromkeys(names, "test")

    async def whatsapp_token(self, code: str) -> str:
        return code

    async def whatsapp_number(self, token: str, phone_number_id: str) -> WhatsAppNumber:
        return WhatsAppNumber(phone_number_id, "Test shop", "+971 50 000 0000", "GREEN")

    async def whatsapp_numbers(self, token: str, waba_id: str) -> list[WhatsAppNumber]:
        return [
            WhatsAppNumber(f"test-{token}", "Test shop", "+971 50 000 0000", "GREEN", True),
        ]

    async def register_number(self, account: Account, pin: str) -> None: ...

    async def start_import(
        self, account: Account, what: Literal["contacts", "history"]
    ) -> None: ...

    def instagram_login_url(self, state: str) -> str:
        """Straight back to us, as if the person had approved."""
        return f"{self.instagram_callback}?code=test.shop&state={state}"

    async def instagram_account(self, code: str) -> InstagramAccount:
        return InstagramAccount(f"test-{code}", code, "test-person", "test", _in_60_days())

    async def refresh_instagram_token(self, token: str) -> tuple[str, datetime]:
        return token, _in_60_days()

    async def facebook_pages(self, code: str) -> tuple[str, list[FacebookPage]]:
        names = ("Test shop", "Second test shop")
        return "test-person", [
            FacebookPage(f"test-{code}-{n}", name, "test") for n, name in enumerate(names)
        ]

    async def subscribe(self, account: Account) -> None: ...

    async def is_subscribed(self, account: Account) -> bool:
        return True

    async def unsubscribe(self, account: Account) -> None: ...

from dataclasses import dataclass, field

from app.ports.email import EmailSender


@dataclass
class FakeEmail(EmailSender):
    sent: list[tuple[str, str, str]] = field(default_factory=list)
    failures: int = 0
    """How many of the next tries fail."""

    async def send(self, to: str, subject: str, text: str) -> None:
        if self.failures:
            self.failures -= 1
            raise ConnectionError("Brevo is down")
        self.sent.append((to, subject, text))

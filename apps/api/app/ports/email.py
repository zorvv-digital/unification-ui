from abc import ABC, abstractmethod


class EmailSender(ABC):
    """Sends our own emails. Login emails (reset, verify) are sent by the login service."""

    @abstractmethod
    async def send(self, to: str, subject: str, text: str) -> None:
        """Raises when the email wasn't accepted, so the job tries again."""

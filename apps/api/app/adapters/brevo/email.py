import httpx

from app.ports.email import EmailSender


class BrevoEmail(EmailSender):
    def __init__(
        self, api_key: str, sender: str, transport: httpx.AsyncBaseTransport | None = None
    ):
        self.api_key = api_key
        self.sender = sender
        self.transport = transport

    async def send(self, to: str, subject: str, text: str) -> None:
        async with httpx.AsyncClient(transport=self.transport, timeout=15) as client:
            response = await client.post(
                "https://api.brevo.com/v3/smtp/email",
                headers={"api-key": self.api_key},
                json={
                    "sender": {"email": self.sender},
                    "to": [{"email": to}],
                    "subject": subject,
                    "textContent": text,
                },
            )
        response.raise_for_status()

import logging

from app.ports.email import EmailSender

log = logging.getLogger("email")


class LogEmail(EmailSender):
    """Stand-in for Brevo: writes the whole email, with its link, to the log."""

    async def send(self, to: str, subject: str, text: str) -> None:
        log.info("Email to %s: %s\n%s", to, subject, text)

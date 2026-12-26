from abc import ABC, abstractmethod


class SpeechToText(ABC):
    """Turns a voice note into text."""

    @abstractmethod
    async def transcribe(self, audio: bytes, mime: str) -> str | None:
        """`None`: no text, so the AI doesn't reply."""

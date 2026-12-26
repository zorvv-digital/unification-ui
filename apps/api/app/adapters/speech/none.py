from app.ports.speech import SpeechToText


class NoSpeech(SpeechToText):
    """Version 1 has no provider yet. Allowed in production."""

    async def transcribe(self, audio: bytes, mime: str) -> str | None:
        return None

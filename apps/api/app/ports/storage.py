from abc import ABC, abstractmethod


class Storage(ABC):
    """Keeps files and media. Private: people open a file only with a signed link."""

    @abstractmethod
    async def save(self, key: str, data: bytes, mime: str) -> None: ...

    @abstractmethod
    async def read(self, key: str) -> bytes: ...

    @abstractmethod
    async def delete(self, key: str) -> None:
        """No error when it's already gone."""

    @abstractmethod
    def url(self, key: str) -> str:
        """A link that works for 15 minutes."""

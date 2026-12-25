from collections.abc import Iterator

import pytest

from app.adapters.registry import get_channel


@pytest.fixture(autouse=True)
def channel() -> Iterator[None]:
    """Forgets what earlier tests sent."""
    get_channel().sent.clear()
    get_channel().failures.clear()
    yield

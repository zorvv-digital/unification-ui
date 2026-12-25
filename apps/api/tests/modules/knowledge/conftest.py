from collections.abc import Callable

import pytest

from tests.people import Person, add_member


@pytest.fixture
def omar(people: Callable[..., Person]) -> Person:
    """The admin of business A."""
    return people("Omar")


@pytest.fixture
async def a(omar: Person) -> str:
    return await omar.new_workspace("A")


@pytest.fixture
def bilal(people: Callable[..., Person]) -> Person:
    """The admin of business B."""
    return people("Bilal")


@pytest.fixture
async def b(bilal: Person) -> str:
    return await bilal.new_workspace("B")


@pytest.fixture
async def sara(people: Callable[..., Person], a: str) -> Person:
    """A salesperson of A with the standard permissions."""
    sara = people("Sara")
    await add_member(a, sara)
    return sara

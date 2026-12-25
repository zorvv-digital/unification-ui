"""Ids of the example data, the same on every call. Removed when the last example is replaced."""

from uuid import UUID


def example_id(group: int, number: int) -> UUID:
    return UUID(int=(0xE << 124) | (0x4 << 76) | (0x8 << 60) | (group << 32) | number)


WORKSPACE, OTHER_WORKSPACE = example_id(1, 1), example_id(1, 2)
OMAR, MARIAM, AHMED = (example_id(2, n) for n in (1, 2, 3))
SARA_WHATSAPP, SARA_INSTAGRAM, KHALID, LINA = (example_id(3, n) for n in (1, 2, 3, 4))
CITY, CAR = example_id(4, 1), example_id(4, 2)
CHAT_OPEN, CHAT_PERSON_ONLY, CHAT_CLOSED = (example_id(5, n) for n in (1, 2, 3))
IPHONE, PIXEL, CASE = (example_id(6, n) for n in (1, 2, 3))

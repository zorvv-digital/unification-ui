from io import BytesIO

import pytest
from starlette.datastructures import UploadFile

from app.core.errors import ApiError
from app.core.files import MB, check_upload

PNG = b"\x89PNG\r\n\x1a\n"


def upload(name: str, data: bytes) -> UploadFile:
    return UploadFile(BytesIO(data), size=len(data), filename=name)


async def refused(file: UploadFile, **options: bool) -> dict:
    with pytest.raises(ApiError) as error:
        await check_upload(file, **options)
    return {"status": error.value.status, **error.value.body}


async def test_type_comes_from_the_content() -> None:
    file = await check_upload(upload("Price list 2026.pdf", PNG + b"rest"))
    assert (file.mime, file.name, file.data) == ("image/png", "Price list 2026", PNG + b"rest")


async def test_fake_type() -> None:
    answer = await refused(upload("list.pdf", b"MZ program"))
    assert (answer["status"], answer["message"]) == (422, "Upload a PDF, JPG or PNG.")


async def test_only_images() -> None:
    answer = await refused(upload("list.pdf", b"%PDF-1.7"), images_only=True)
    assert answer["message"] == "Upload a JPG or PNG."


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (PNG + bytes(7 * MB - 8), "This image is 7 MB. Images can be up to 5 MB."),
        (PNG + bytes(5 * MB), "This image is 5.1 MB. Images can be up to 5 MB."),
        (b"%PDF-" + bytes(26 * MB - 5), "This PDF is 26 MB. PDFs can be up to 25 MB."),
    ],
    ids=["image", "just over", "pdf"],
)
async def test_too_big(data: bytes, message: str) -> None:
    answer = await refused(upload("a", data))
    assert (answer["status"], answer["error"]) == (413, "file_too_large")
    assert answer["message"] == message


async def test_exactly_the_limit() -> None:
    assert await check_upload(upload("a.png", PNG + bytes(5 * MB - 8)))

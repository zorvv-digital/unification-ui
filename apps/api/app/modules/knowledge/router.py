from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response, UploadFile

from app.core.schemas import ERRORS, Page
from app.modules.example_ids import example_id
from app.modules.knowledge import examples
from app.modules.knowledge.schemas import (
    File,
    FileChange,
    ImportStarted,
    Instruction,
    InstructionChange,
    NewInstruction,
    NewOffer,
    NewProduct,
    Offer,
    OfferChange,
    Product,
    ProductChange,
    ProductImport,
)

router = APIRouter(prefix="/api/v1/workspaces/{wid}", tags=["knowledge"], responses=ERRORS)

CSV = {200: {"content": {"text/csv": {"schema": {"type": "string"}}}, "description": "CSV file"}}


@router.get("/products")
async def list_products(
    wid: UUID,
    q: Annotated[str | None, Query(description="Name or category; small typos are fine")] = None,
    category: str | None = None,
    cursor: str | None = None,
) -> Page[Product]:
    """By name, 50 per page."""
    items = [p for p in examples.PRODUCTS if (q or "").lower() in p.name.lower()]
    return Page(items=items, next_cursor=None)


@router.post("/products", status_code=201)
async def add_product(wid: UUID, body: NewProduct) -> Product:
    return Product(id=example_id(6, 9), image_url=None, **body.model_dump())


@router.get("/products/import-template.csv", response_class=Response, responses=CSV)
async def get_import_template(wid: UUID) -> Response:
    return Response(
        "name,price,description,category,enabled\niPhone 16,3199.00,128 GB,Phones,yes\n",
        media_type="text/csv",
    )


@router.post("/products/import", status_code=202)
async def import_products(wid: UUID, file: UploadFile) -> ImportStarted:
    return ImportStarted(import_id=example_id(15, 1))


@router.get("/products/imports/{import_id}")
async def get_import(wid: UUID, import_id: UUID) -> ProductImport:
    """Ask again every 2 seconds while it is `running`."""
    return examples.IMPORT


@router.patch("/products/{product_id}")
async def change_product(wid: UUID, product_id: UUID, body: ProductChange) -> Product:
    product = next((p for p in examples.PRODUCTS if p.id == product_id), examples.PRODUCTS[0])
    return product.model_copy(update=body.model_dump(exclude_unset=True))


@router.delete("/products/{product_id}", status_code=204)
async def delete_product(wid: UUID, product_id: UUID) -> None: ...


@router.post("/products/{product_id}/image")
async def set_product_image(wid: UUID, product_id: UUID, file: UploadFile) -> Product:
    """JPG or PNG up to 5 MB. Replaces the old picture."""
    return examples.PRODUCTS[0]


@router.get("/files")
async def list_files(wid: UUID) -> Page[File]:
    return Page(items=examples.FILES, next_cursor=None)


@router.post("/files", status_code=201)
async def upload_file(wid: UUID, file: UploadFile) -> File:
    """PDF up to 25 MB, JPG or PNG up to 5 MB."""
    return examples.FILES[0]


@router.patch("/files/{file_id}")
async def rename_file(wid: UUID, file_id: UUID, body: FileChange) -> File:
    return examples.FILES[0].model_copy(update={"name": body.name})


@router.delete("/files/{file_id}", status_code=204)
async def delete_file(wid: UUID, file_id: UUID) -> None: ...


@router.get("/instructions")
async def list_instructions(wid: UUID) -> Page[Instruction]:
    return Page(items=examples.INSTRUCTIONS, next_cursor=None)


@router.post("/instructions", status_code=201)
async def add_instruction(wid: UUID, body: NewInstruction) -> Instruction:
    return Instruction(id=example_id(13, 9), updated_at=datetime.now(UTC), **body.model_dump())


@router.patch("/instructions/{instruction_id}")
async def change_instruction(
    wid: UUID, instruction_id: UUID, body: InstructionChange
) -> Instruction:
    return examples.INSTRUCTIONS[0].model_copy(update=body.model_dump(exclude_unset=True))


@router.delete("/instructions/{instruction_id}", status_code=204)
async def delete_instruction(wid: UUID, instruction_id: UUID) -> None: ...


@router.get("/offers")
async def list_offers(wid: UUID) -> Page[Offer]:
    return Page(items=examples.OFFERS, next_cursor=None)


@router.post("/offers", status_code=201)
async def add_offer(wid: UUID, body: NewOffer) -> Offer:
    values = body.model_dump()
    values["valid_from"] = values["valid_from"] or examples.TODAY
    return Offer(id=example_id(14, 9), status="active", **values)


@router.patch("/offers/{offer_id}")
async def change_offer(wid: UUID, offer_id: UUID, body: OfferChange) -> Offer:
    return examples.OFFERS[0].model_copy(update=body.model_dump(exclude_unset=True))


@router.delete("/offers/{offer_id}", status_code=204)
async def delete_offer(wid: UUID, offer_id: UUID) -> None: ...

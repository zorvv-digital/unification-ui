from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, UploadFile

from app.core.db import Session
from app.core.schemas import ERRORS, Page
from app.modules.identity.access import Access, Member, allowed_to
from app.modules.knowledge import files, instructions, offers, product_import, products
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

KnowledgeEditor = Annotated[Access, Depends(allowed_to("knowledge.edit"))]
OfferEditor = Annotated[Access, Depends(allowed_to("offers.edit"))]
CSV = {200: {"content": {"text/csv": {"schema": {"type": "string"}}}, "description": "CSV file"}}


@router.get("/products")
async def list_products(
    session: Session,
    member: Member,
    q: Annotated[str | None, Query(description="Name or category; small typos are fine")] = None,
    category: str | None = None,
    cursor: str | None = None,
) -> Page[Product]:
    """By name, 50 per page."""
    return await products.list_products(session, member.workspace.id, q, category, cursor)


@router.post("/products", status_code=201)
async def add_product(session: Session, editor: KnowledgeEditor, body: NewProduct) -> Product:
    return await products.add_product(session, editor.workspace.id, body)


@router.get("/products/import-template.csv", response_class=Response, responses=CSV)
async def get_import_template(_: Member) -> Response:
    return Response(product_import.TEMPLATE, media_type="text/csv")


@router.post("/products/import", status_code=202)
async def import_products(
    session: Session, editor: KnowledgeEditor, file: UploadFile
) -> ImportStarted:
    return ImportStarted(import_id=await product_import.start_import(session, editor, file))


@router.get("/products/imports/{import_id}")
async def get_import(session: Session, member: Member, import_id: UUID) -> ProductImport:
    """Ask again every 2 seconds while it is `running`."""
    return await product_import.get_import(session, member.workspace.id, import_id)


@router.patch("/products/{product_id}")
async def change_product(
    session: Session, editor: KnowledgeEditor, product_id: UUID, body: ProductChange
) -> Product:
    return await products.change_product(session, editor.workspace.id, product_id, body)


@router.delete("/products/{product_id}", status_code=204)
async def delete_product(session: Session, editor: KnowledgeEditor, product_id: UUID) -> None:
    await products.delete_product(session, editor.workspace.id, product_id)


@router.post("/products/{product_id}/image")
async def set_product_image(
    session: Session, editor: KnowledgeEditor, product_id: UUID, file: UploadFile
) -> Product:
    """JPG or PNG up to 5 MB. Replaces the old picture."""
    return await products.set_image(session, editor.workspace.id, product_id, file)


@router.get("/files")
async def list_files(session: Session, member: Member) -> Page[File]:
    return await files.list_files(session, member.workspace.id)


@router.post("/files", status_code=201)
async def upload_file(session: Session, editor: KnowledgeEditor, file: UploadFile) -> File:
    """PDF up to 25 MB, JPG or PNG up to 5 MB."""
    return await files.upload_file(session, editor, file)


@router.patch("/files/{file_id}")
async def rename_file(
    session: Session, editor: KnowledgeEditor, file_id: UUID, body: FileChange
) -> File:
    return await files.rename_file(session, editor.workspace.id, file_id, body.name)


@router.delete("/files/{file_id}", status_code=204)
async def delete_file(session: Session, editor: KnowledgeEditor, file_id: UUID) -> None:
    await files.delete_file(session, editor.workspace.id, file_id)


@router.get("/instructions")
async def list_instructions(session: Session, member: Member) -> Page[Instruction]:
    return await instructions.list_instructions(session, member.workspace.id)


@router.post("/instructions", status_code=201)
async def add_instruction(
    session: Session, editor: KnowledgeEditor, body: NewInstruction
) -> Instruction:
    return await instructions.add_instruction(session, editor.workspace.id, body)


@router.patch("/instructions/{instruction_id}")
async def change_instruction(
    session: Session, editor: KnowledgeEditor, instruction_id: UUID, body: InstructionChange
) -> Instruction:
    return await instructions.change_instruction(session, editor.workspace.id, instruction_id, body)


@router.delete("/instructions/{instruction_id}", status_code=204)
async def delete_instruction(
    session: Session, editor: KnowledgeEditor, instruction_id: UUID
) -> None:
    await instructions.delete_instruction(session, editor.workspace.id, instruction_id)


@router.get("/offers")
async def list_offers(session: Session, member: Member) -> Page[Offer]:
    return await offers.list_offers(session, member.workspace)


@router.post("/offers", status_code=201)
async def add_offer(session: Session, editor: OfferEditor, body: NewOffer) -> Offer:
    return await offers.add_offer(session, editor.workspace, body)


@router.patch("/offers/{offer_id}")
async def change_offer(
    session: Session, editor: OfferEditor, offer_id: UUID, body: OfferChange
) -> Offer:
    return await offers.change_offer(session, editor.workspace, offer_id, body)


@router.delete("/offers/{offer_id}", status_code=204)
async def delete_offer(session: Session, editor: OfferEditor, offer_id: UUID) -> None:
    await offers.delete_offer(session, editor.workspace.id, offer_id)

"""Products from a CSV file. The file is checked at once; a job saves the rows (T3)."""

import csv
import io
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from fastapi import UploadFile
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_storage
from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.core.errors import ApiError, not_found, validation_error
from app.core.files import MB, stored
from app.jobs.app import enqueue, job
from app.modules.identity.access import Access
from app.modules.knowledge.models import Product, ProductImport
from app.modules.knowledge.schemas import NewProduct
from app.modules.knowledge.schemas import ProductImport as ProductImportOut
from app.modules.plans.service import get_usage, require_limit

TEMPLATE = "name,price,description,category,enabled\niPhone 16,3199.00,128 GB,Phones,yes\n"
COLUMNS = {
    "name": "name",
    "price": "price_aed",
    "description": "description",
    "category": "category",
    "enabled": "enabled",
}
_COLUMN_OF = {field: column for column, field in COLUMNS.items()}


@dataclass
class Row:
    number: int
    """As Excel counts: the header is row 1."""
    values: dict[str, Any]
    """Only the cells that are filled in."""
    reason: str | None = None


class NotACsv(Exception): ...


def _reason(error: dict[str, Any]) -> str:
    column = _COLUMN_OF[error["loc"][0]]
    match error["type"]:
        case "missing" | "string_too_short":
            return f"{column} is missing"
        case "string_too_long":
            return f"{column} is longer than {error['ctx']['max_length']} characters"
        case "greater_than_equal":
            return f"{column} can't be below 0"
        case "decimal_max_places":
            return f"{column} has more than 2 decimals"
        case "decimal_max_digits" | "decimal_whole_digits":
            return f"{column} is too high"
        case "bool_parsing":
            return f"{column} must be yes or no"
    return f"{column} isn't a number"


def read_rows(data: bytes) -> Iterator[Row]:
    """Excel's own way of saving (`;`, a mark at the start) works too."""
    try:
        text = data.decode("utf-8-sig")
        first_line = text.partition("\n")[0]
        delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
        lines = list(csv.reader(io.StringIO(text), delimiter=delimiter, strict=True))
    except (UnicodeDecodeError, csv.Error) as error:
        raise NotACsv from error
    header = [cell.strip().lower() for cell in lines[0]] if lines else []
    if "name" not in header:
        raise NotACsv
    for number, cells in enumerate(lines[1:], start=2):
        values = {
            COLUMNS[column]: cell.strip()
            for column, cell in zip(header, cells, strict=False)
            if column in COLUMNS and cell.strip()
        }
        if not any(cell.strip() for cell in cells):
            continue
        try:
            product = NewProduct.model_validate(values)
            yield Row(number, product.model_dump(include=set(values)))
        except ValidationError as error:
            yield Row(number, {}, _reason(error.errors()[0]))


async def _find_existing(session: AsyncSession, workspace_id: UUID) -> dict[str, Product]:
    products = await session.scalars(
        select(Product)
        .where(Product.workspace_id == workspace_id)
        .order_by(Product.created_at.desc())
    )
    return {product.name.lower(): product for product in products}  # same name twice: the oldest


async def start_import(session: AsyncSession, access: Access, upload: UploadFile) -> UUID:
    workspace_id = access.workspace.id
    limit_mb = get_settings().csv_max_mb
    if upload.size > limit_mb * MB:
        raise ApiError(
            413,
            "file_too_large",
            f"This file is {-(-upload.size // MB)} MB. CSV files can be up to {limit_mb} MB.",
        )
    data = await upload.read()
    try:
        rows = list(read_rows(data))
    except NotACsv:
        raise validation_error(
            {"file": "This file can't be read. Download the template and fill it in."}
        ) from None

    known = await _find_existing(session, workspace_id)
    new = {row.values["name"].lower() for row in rows if not row.reason} - known.keys()
    used, limit = await get_usage(session, workspace_id, "products")
    room = max(limit - used, 0)
    if len(new) > room:
        raise ApiError(
            403,
            "limit_reached",
            f"This file adds {len(new):,} products, but you have room for {room:,}. "
            "Shorten the file, or contact us to add more.",
            limit=limit,
            used=used,
        )

    async with stored(workspace_id, data, "text/csv") as key:
        product_import = ProductImport(
            workspace_id=workspace_id, created_by=access.user.id, storage_key=key
        )
        session.add(product_import)
        await session.flush()
        await enqueue(session, "products.import", import_id=str(product_import.id))
        await session.commit()
    return product_import.id


async def get_import(
    session: AsyncSession, workspace_id: UUID, import_id: UUID
) -> ProductImportOut:
    product_import = await session.scalar(
        select(ProductImport).where(
            ProductImport.id == import_id, ProductImport.workspace_id == workspace_id
        )
    )
    if product_import is None:
        raise not_found()
    return ProductImportOut.model_validate(product_import, from_attributes=True)


async def _import_failed(import_id: str) -> None:
    async with get_sessionmaker()() as session:
        product_import = await session.get_one(ProductImport, UUID(import_id))
        product_import.status = "failed"
        await session.commit()
    await get_storage().delete(product_import.storage_key)


@job("products.import", queue="slow", on_failed=_import_failed)
async def import_products(import_id: str) -> None:
    """All rows in one transaction. Why: a job that runs twice then adds nothing twice."""
    async with get_sessionmaker()() as session:
        result = await session.get_one(ProductImport, UUID(import_id))
        if result.status != "running":
            return
        workspace_id = result.workspace_id
        rows = list(read_rows(await get_storage().read(result.storage_key)))
        # Locks the business, so nothing is added between counting and saving.
        await require_limit(session, workspace_id, "products", adding=0)
        known = await _find_existing(session, workspace_id)
        used, limit = await get_usage(session, workspace_id, "products")
        errors = []
        result.created = result.updated = 0
        for row in rows:
            if not row.reason and row.values["name"].lower() in known:
                product = known[row.values["name"].lower()]
                for field, value in row.values.items():
                    setattr(product, field, value)
                result.updated += 1
            elif not row.reason and used + result.created < limit:
                product = Product(workspace_id=workspace_id, **row.values)
                session.add(product)
                known[product.name.lower()] = product
                result.created += 1
            else:
                reason = row.reason or f"the limit of {limit:,} products is reached"
                errors.append({"row": row.number, "reason": reason})
        result.failed, result.errors = len(errors), errors
        result.status = "done"
        await session.commit()
    await get_storage().delete(result.storage_key)

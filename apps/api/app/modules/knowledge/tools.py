"""What the AI may look up and send. It only ever sees its own business (`context`)."""

import json
import mimetypes
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.modules.ai.tools import FileToSend, ToolContext, ai_tool
from app.modules.knowledge.files import find_file
from app.modules.knowledge.instructions import find_instruction
from app.modules.knowledge.offers import find_active_offers
from app.modules.knowledge.products import find_enabled_product, search_enabled_products
from app.ports.agent_runtime import Tool

NOT_FOUND = "not found"
MOST_PRODUCTS = 5


def _json(**values: object) -> str:
    return json.dumps(values, ensure_ascii=False, default=str)


def _id(text: str) -> UUID | None:
    try:
        return UUID(text)
    except ValueError:
        return None


class SearchProducts(BaseModel):
    query: str = Field(description="A few words: a name, a kind of product. Typos are fine.")
    category: str | None = Field(description="Exactly as a product showed it, or null.")


@ai_tool("reads")
def search_products(context: ToolContext) -> Tool:
    async def run(asked: SearchProducts) -> str:
        async with get_sessionmaker()() as session:
            products = await search_enabled_products(
                session, context.workspace_id, asked.query, asked.category, MOST_PRODUCTS
            )
        return _json(
            products=[
                {
                    "id": product.id,
                    "name": product.name,
                    "price_aed": product.price_aed,
                    "category": product.category,
                    "description": product.description,
                    "has_image": product.image_key is not None,
                }
                for product in products
            ]
        )

    return Tool(
        "search_products",
        "Finds up to 5 products of this business with their price in AED. A price of null means"
        " that you don't have the price.",
        SearchProducts,
        run,
    )


class FindOffers(BaseModel):
    product_id: str | None = Field(description="Only offers for this product; null for all.")


@ai_tool("reads")
def find_offers(context: ToolContext) -> Tool:
    async def run(asked: FindOffers) -> str:
        product_id = _id(asked.product_id) if asked.product_id else None
        if asked.product_id and product_id is None:
            return _json(offers=[])
        async with get_sessionmaker()() as session:
            offers = await find_active_offers(
                session, context.workspace_id, context.timezone, product_id
            )
        return _json(
            offers=[
                {
                    "title": offer.title,
                    "description": offer.description,
                    "discount": f"{offer.discount_value.normalize():f}%"
                    if offer.discount_type == "percent"
                    else f"AED {offer.discount_value}",
                    "last_day": offer.valid_to,
                    "for": "all products" if offer.all_products else products,
                    "policy_tell_only_if_asked": offer.policy,
                }
                for offer, products in offers
            ]
        )

    return Tool(
        "find_offers",
        "The offers that are valid today. Any other discount doesn't exist.",
        FindOffers,
        run,
    )


class ReadInstruction(BaseModel):
    name: str = Field(description="Exactly as in the list of instructions.")


@ai_tool("reads")
def read_instruction(context: ToolContext) -> Tool:
    async def run(asked: ReadInstruction) -> str:
        async with get_sessionmaker()() as session:
            instruction = await find_instruction(session, context.workspace_id, asked.name)
        return _json(text=instruction.body) if instruction else NOT_FOUND

    return Tool(
        "read_instruction",
        "The full text of one of the business's instructions.",
        ReadInstruction,
        run,
    )


def _note_file(context: ToolContext, file: FileToSend) -> str:
    if file not in context.files:
        if len(context.files) >= get_settings().ai_max_files:
            return "Not sent: too many files in one reply."
        context.files.append(file)
    return "It is sent together with your reply."


class SendFile(BaseModel):
    file_id: str = Field(description="The id from the list of files.")


@ai_tool("acts")
def send_file(context: ToolContext) -> Tool:
    async def run(asked: SendFile) -> str:
        async with get_sessionmaker()() as session:
            id = _id(asked.file_id)
            file = await find_file(session, context.workspace_id, id) if id else None
        if file is None:
            return NOT_FOUND
        ending = mimetypes.guess_extension(file.mime) or ""
        return _note_file(context, FileToSend(file.storage_key, file.mime, file.name + ending))

    return Tool("send_file", "Sends one of the business's files in this chat.", SendFile, run)


class SendProductImage(BaseModel):
    product_id: str = Field(description="The id from search_products.")


@ai_tool("acts")
def send_product_image(context: ToolContext) -> Tool:
    async def run(asked: SendProductImage) -> str:
        async with get_sessionmaker()() as session:
            id = _id(asked.product_id)
            product = await find_enabled_product(session, context.workspace_id, id) if id else None
        if product is None or product.image_key is None:
            return NOT_FOUND
        mime = mimetypes.guess_type(product.image_key)[0] or "image/jpeg"
        ending = mimetypes.guess_extension(mime) or ""
        return _note_file(context, FileToSend(product.image_key, mime, product.name + ending))

    return Tool(
        "send_product_image", "Sends the picture of a product in this chat.", SendProductImage, run
    )

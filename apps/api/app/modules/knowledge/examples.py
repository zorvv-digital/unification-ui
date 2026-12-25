from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.modules.example_ids import CASE, IPHONE, PIXEL, example_id
from app.modules.knowledge.schemas import File, Instruction, Offer, Product, ProductImport

NOW = datetime.now(UTC).replace(microsecond=0)
TODAY = NOW.date()

PRODUCTS = [
    Product(
        id=IPHONE,
        name="iPhone 16",
        price_aed=Decimal("3199.00"),
        description="128 GB",
        category="Phones",
        image_url="https://placehold.co/400x400.png",
        enabled=True,
    ),
    Product(
        id=PIXEL,
        name="Pixel 10",
        price_aed=Decimal("2599.00"),
        description=None,
        category="Phones",
        image_url=None,
        enabled=False,
    ),
    Product(
        id=CASE,
        name="غطاء هاتف",
        price_aed=None,
        description=None,
        category=None,
        image_url=None,
        enabled=True,
    ),
]
IMPORT = ProductImport(
    status="done",
    created=180,
    updated=17,
    failed=3,
    errors=[
        ProductImport.RowError(row=12, reason="price isn't a number"),
        ProductImport.RowError(row=40, reason="name is missing"),
        ProductImport.RowError(row=77, reason="price isn't a number"),
    ],
)
FILES = [
    File(
        id=example_id(12, 1),
        name="Price list 2026",
        mime="application/pdf",
        size_bytes=210344,
        url="https://example.com/price-list.pdf",
        created_at=NOW - timedelta(days=4),
    ),
    File(
        id=example_id(12, 2),
        name="Shop front",
        mime="image/jpeg",
        size_bytes=1480211,
        url="https://placehold.co/800x600.jpg",
        created_at=NOW - timedelta(days=1),
    ),
]
INSTRUCTIONS = [
    Instruction(
        id=example_id(13, 1),
        name="EMI questions",
        description="When a customer asks about paying monthly",
        body="We offer 3, 6 and 12 months with most banks. Send the file 'EMI' and ask which bank.",
        updated_at=NOW - timedelta(days=2),
    )
]
OFFERS = [
    Offer(
        id=example_id(14, 1),
        title="Weekend offer",
        description="On every phone",
        discount_type="percent",
        discount_value=Decimal("10.00"),
        valid_from=TODAY - timedelta(days=1),
        valid_to=TODAY + timedelta(days=2),
        policy="Not together with other offers.",
        all_products=False,
        product_ids=[IPHONE, PIXEL],
        enabled=True,
        status="active",
    ),
    Offer(
        id=example_id(14, 2),
        title="Eid offer",
        description="",
        discount_type="aed",
        discount_value=Decimal("150.00"),
        valid_from=TODAY + timedelta(days=60),
        valid_to=TODAY + timedelta(days=75),
        policy=None,
        all_products=True,
        product_ids=[],
        enabled=True,
        status="scheduled",
    ),
]

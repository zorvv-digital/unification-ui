from app.modules.admin.schemas import AdminWorkspace, Limits, Usage
from app.modules.example_ids import OTHER_WORKSPACE, WORKSPACE

WORKSPACES = [
    AdminWorkspace(
        id=WORKSPACE,
        name="Al Noor Mobiles",
        owner_email="omar@example.com",
        members=Usage(used=5, limit=20),
        ai_replies_this_month=12400,
        channels=AdminWorkspace.Channels(connected=3, disconnected=["whatsapp"]),
        status="active",
    ),
    AdminWorkspace(
        id=OTHER_WORKSPACE,
        name="Test Perfumes",
        owner_email="owner@example.com",
        members=Usage(used=40, limit=40),
        ai_replies_this_month=0,
        channels=AdminWorkspace.Channels(connected=1, disconnected=[]),
        status="blocked",
    ),
]
LIMITS = Limits(
    members=Usage(used=5, limit=20),
    products=Usage(used=1240, limit=5000),
    files=Usage(used=12, limit=200),
    instructions=Usage(used=3, limit=50),
    tags=Usage(used=0, limit=50),
    contact_fields=Usage(used=2, limit=10),
)

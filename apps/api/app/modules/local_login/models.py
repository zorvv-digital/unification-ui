from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.models import Id, Time


class LocalAccount(Base):
    """An account of the test login. Empty when the real login is used."""

    __tablename__ = "local_accounts"

    id: Mapped[Id]
    email: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    password_hash: Mapped[str | None]
    """`None` = only ever used the Google button."""
    email_verified: Mapped[bool]


class LocalLoginLink(Base):
    """A link from a test email. Works once."""

    __tablename__ = "local_login_links"

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    account_id: Mapped[UUID]
    purpose: Mapped[str]
    expires_at: Mapped[Time]

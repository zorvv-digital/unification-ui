"""Test login: takes the place of Supabase on a developer's computer. Never in production.

Same rules as the real one: same email = same account, Google = verified, an unknown email gets
the same answer. Not in the API types: only `apps/web/src/lib/auth/local.ts` calls it.
"""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter
from fastapi.responses import RedirectResponse
from pydantic import AfterValidator, BaseModel, EmailStr
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.local.auth import make_token
from app.adapters.registry import get_email_sender
from app.core.config import get_settings
from app.core.db import Session
from app.core.errors import ApiError
from app.core.schemas import Text
from app.core.secrets import new_token, token_hash
from app.modules.identity.access import LoggedIn
from app.modules.local_login.models import LocalAccount, LocalLoginLink
from app.ports.auth import Identity

router = APIRouter(prefix="/api/v1/local-login", include_in_schema=False)


def _long_enough(password: str) -> str:
    if len(password) < 8:
        raise ValueError("Use at least 8 characters.")
    return password


NewPassword = Annotated[str, AfterValidator(_long_enough)]
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class SignUp(BaseModel):
    name: Text(200)
    email: Email
    password: NewPassword


class LogIn(BaseModel):
    email: Email
    password: str


class EmailOnly(BaseModel):
    email: Email


class ResetPassword(BaseModel):
    token: str
    password: NewPassword


class Token(BaseModel):
    access_token: str


def _hash(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=salt.encode(), n=2**14, r=8, p=1)
    return f"{salt}${digest.hex()}"


def _matches(password: str, stored: str | None) -> bool:
    return stored is not None and secrets.compare_digest(
        stored, _hash(password, stored.split("$")[0])
    )


def _token(account: LocalAccount, *, google: bool = False) -> Token:
    identity = Identity(
        id=account.id,
        email=account.email,
        name=account.name,
        email_verified=account.email_verified,
        signed_in_with_google=google,
    )
    return Token(access_token=make_token(identity))


async def _find(session: AsyncSession, email: str) -> LocalAccount | None:
    return await session.scalar(select(LocalAccount).where(LocalAccount.email == email))


async def _new_link(session: AsyncSession, account: LocalAccount, purpose: str) -> str:
    token = new_token()
    session.add(
        LocalLoginLink(
            token_hash=token_hash(token),
            account_id=account.id,
            purpose=purpose,
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )
    )
    return token


async def _use_link(
    session: AsyncSession, token: str, purpose: Literal["reset", "verify"]
) -> LocalAccount:
    account_id = await session.scalar(
        delete(LocalLoginLink)
        .where(
            LocalLoginLink.token_hash == token_hash(token),
            LocalLoginLink.purpose == purpose,
            LocalLoginLink.expires_at > datetime.now(UTC),
        )
        .returning(LocalLoginLink.account_id)
    )
    if account_id is None:
        raise ApiError(410, "link_invalid", "This link is no longer valid. Send a new link.")
    return await session.get_one(LocalAccount, account_id)


async def _send_verification(session: AsyncSession, account: LocalAccount) -> None:
    token = await _new_link(session, account, "verify")
    link = f"{get_settings().api_url}{router.prefix}/verify?token={token}"
    await get_email_sender().send(account.email, "Verify your email", link)


@router.post("/sign-up", status_code=201)
async def sign_up(session: Session, body: SignUp) -> Token:
    if await _find(session, body.email):
        raise ApiError(409, "email_taken", "This email already has an account. Log in.")
    account = LocalAccount(
        email=body.email,
        name=body.name,
        password_hash=_hash(body.password),
        email_verified=False,
    )
    session.add(account)
    await session.flush()
    await _send_verification(session, account)
    await session.commit()
    return _token(account)


@router.post("/log-in")
async def log_in(session: Session, body: LogIn) -> Token:
    account = await _find(session, body.email)
    if account is None or not _matches(body.password, account.password_hash):
        raise ApiError(401, "wrong_login", "Email or password is incorrect.")
    return _token(account)


@router.post("/google")
async def google(session: Session, body: EmailOnly) -> Token:
    """The test "Continue with Google" button: the person types which Google account to be."""
    account = await _find(session, body.email)
    if account is None:
        account = LocalAccount(email=body.email, name=body.email.split("@")[0])
        session.add(account)
    account.email_verified = True
    await session.commit()
    return _token(account, google=True)


@router.get("/as")
async def open_as(session: Session, email: Email) -> RedirectResponse:
    """Opens the web app as this person, without the login screen: for building other screens."""
    login = (await google(session, EmailOnly(email=email))).access_token
    return RedirectResponse(f"{get_settings().web_url}/#local_login={login}")


@router.post("/reset-email", status_code=204)
async def send_reset_email(session: Session, body: EmailOnly) -> None:
    account = await _find(session, body.email)
    if account:
        token = await _new_link(session, account, "reset")
        link = f"{get_settings().web_url}/reset-password?token={token}"
        await get_email_sender().send(account.email, "Reset your password", link)
        await session.commit()


@router.post("/reset-password")
async def reset_password(session: Session, body: ResetPassword) -> Token:
    account = await _use_link(session, body.token, "reset")
    account.password_hash = _hash(body.password)
    account.email_verified = True  # only the owner of the mailbox has the link
    await session.commit()
    return _token(account)


@router.post("/resend-verification", status_code=204)
async def resend_verification(session: Session, caller: LoggedIn) -> None:
    await _send_verification(session, await session.get_one(LocalAccount, caller.user.id))
    await session.commit()


@router.get("/verify")
async def verify(session: Session, token: str) -> RedirectResponse:
    """Opened from the email. Goes back to the app with a new login, like the real one does."""
    account = await _use_link(session, token, "verify")
    account.email_verified = True
    await session.commit()
    login = _token(account).access_token
    return RedirectResponse(f"{get_settings().web_url}/#local_login={login}")

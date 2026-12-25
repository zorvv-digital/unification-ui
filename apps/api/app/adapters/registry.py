"""Which adapter runs behind each port. Chosen by settings."""

from functools import lru_cache

from app.adapters.brevo.email import BrevoEmail
from app.adapters.local.auth import LocalAuth
from app.adapters.local.email import LogEmail
from app.adapters.local.storage import LocalStorage
from app.adapters.meta.fake import FakeChannel
from app.adapters.s3.storage import S3Storage
from app.adapters.supabase.auth import SupabaseAuth
from app.core.config import get_settings
from app.ports.auth import AuthProvider
from app.ports.channel import Channel
from app.ports.email import EmailSender
from app.ports.storage import Storage


@lru_cache
def get_auth_provider() -> AuthProvider:
    settings = get_settings()
    if settings.auth_provider == "supabase":
        return SupabaseAuth(settings.supabase_url)
    return LocalAuth()


@lru_cache
def get_email_sender() -> EmailSender:
    settings = get_settings()
    if settings.email_sender == "brevo":
        return BrevoEmail(settings.brevo_api_key.get_secret_value(), settings.email_from)
    return LogEmail()


@lru_cache
def get_storage() -> Storage:
    settings = get_settings()
    if settings.storage == "s3":
        return S3Storage(
            endpoint=settings.s3_endpoint,
            region=settings.s3_region,
            bucket=settings.s3_bucket,
            key_id=settings.s3_access_key_id,
            secret=settings.s3_secret_access_key.get_secret_value(),
            link_seconds=settings.file_link_seconds,
        )
    return LocalStorage(
        settings.local_storage_folder,
        settings.api_url,
        settings.local_login_key,
        settings.file_link_seconds,
    )


@lru_cache
def get_channel() -> Channel:
    if get_settings().channel_provider == "meta":
        raise NotImplementedError("The Meta adapter comes in milestone 2")
    return FakeChannel(get_storage())

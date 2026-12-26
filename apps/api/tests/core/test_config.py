import pytest
from pydantic import ValidationError

from app.core.config import Settings

REAL = {
    "auth_provider": "supabase",
    "supabase_url": "https://project.supabase.co",
    "email_sender": "brevo",
    "brevo_api_key": "key",
    "email_from": "hello@example.com",
    "channel_provider": "meta",
    "meta_app_id": "1",
    "meta_app_secret": "secret",
    "meta_webhook_verify_token": "token",
    "meta_wa_config_id": "2",
    "meta_fb_login_config_id": "3",
    "instagram_app_id": "4",
    "instagram_app_secret": "secret",
    "token_encryption_key": "key",
    "storage": "s3",
    "s3_endpoint": "https://project.storage.supabase.co/storage/v1/s3",
    "s3_region": "me-central-1",
    "s3_access_key_id": "id",
    "s3_secret_access_key": "secret",
    "s3_bucket": "files",
    "ai_runtime": "agno",
}


def test_real_services_run_in_production() -> None:
    assert Settings(_env_file=None, environment="production", **REAL)


@pytest.mark.parametrize(
    "stand_in",
    [
        {"auth_provider": "local"},
        {"email_sender": "log"},
        {"channel_provider": "fake"},
        {"storage": "local"},
        {"ai_runtime": "fake"},
    ],
    ids=str,
)
def test_stand_ins_refuse_to_start_in_production(stand_in: dict) -> None:
    with pytest.raises(ValidationError, match="not allowed in production"):
        Settings(_env_file=None, environment="production", **(REAL | stand_in))


def test_a_real_service_without_its_key_refuses_to_start() -> None:
    with pytest.raises(ValidationError, match="EMAIL_SENDER needs BREVO_API_KEY"):
        Settings(_env_file=None, **(REAL | {"brevo_api_key": ""}))

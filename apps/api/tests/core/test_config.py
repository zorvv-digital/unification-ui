import pytest
from pydantic import ValidationError

from app.core.config import Settings

REAL = {
    "auth_provider": "supabase",
    "supabase_url": "https://project.supabase.co",
    "email_sender": "brevo",
    "brevo_api_key": "key",
    "email_from": "hello@example.com",
}


def test_real_services_run_in_production() -> None:
    assert Settings(_env_file=None, environment="production", **REAL)


@pytest.mark.parametrize(
    "stand_in", [{"auth_provider": "local"}, {"email_sender": "log"}], ids=lambda s: str(s)
)
def test_stand_ins_refuse_to_start_in_production(stand_in: dict) -> None:
    with pytest.raises(ValidationError, match="not allowed in production"):
        Settings(_env_file=None, environment="production", **(REAL | stand_in))


def test_a_real_service_without_its_key_refuses_to_start() -> None:
    with pytest.raises(ValidationError, match="EMAIL_SENDER needs BREVO_API_KEY"):
        Settings(_env_file=None, **(REAL | {"brevo_api_key": ""}))

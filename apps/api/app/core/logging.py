import logging
import re

# Meta wants some secrets in the address, and libraries log addresses.
_SECRETS = re.compile(
    r"(\b(?:access_token|client_secret|fb_exchange_token|input_token|verify_token|code|state)=)"
    r"[^&\s\"']+|(Bearer )[\w.~+/=|-]+"
)


def redact(text: str) -> str:
    return _SECRETS.sub(lambda found: f"{found[1] or found[2]}***", text)


def _hide(value: object) -> object:
    text = str(value)
    hidden = redact(text)
    return value if hidden == text else hidden


class HideSecrets(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = _hide(record.msg)
        if isinstance(record.args, tuple):  # kept apart: uvicorn's formatter reads them one by one
            record.args = tuple(map(_hide, record.args))
        return True


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    hide = HideSecrets()
    for handler in logging.getLogger().handlers:
        handler.addFilter(hide)
    logging.getLogger("uvicorn.access").addFilter(hide)  # it has its own handler

import logging
import re

from app.core.config import Settings

REDACTED = "[REDACTED]"
_URL_CREDENTIALS = re.compile(r"(://[^:/\s@]+:)[^@\s]+(@)")
_BEARER_TOKEN = re.compile(r"(Bearer\s+)[^\s]+", re.IGNORECASE)
_KEY_VALUE = re.compile(
    r"([\w-]*(?:password|passwd|token|secret|api[_-]?key|authorization)[\w-]*)"
    r"([\"']?\s*[:=]\s*[\"']?)"
    r"([^\"'\s,&}]+)",
    re.IGNORECASE,
)


def redact(text: str, secrets: list[str]) -> str:
    for secret in sorted(secrets, key=len, reverse=True):
        if secret:
            text = text.replace(secret, REDACTED)
    text = _URL_CREDENTIALS.sub(r"\1" + REDACTED + r"\2", text)
    text = _BEARER_TOKEN.sub(r"\1" + REDACTED, text)
    text = _KEY_VALUE.sub(r"\1\2" + REDACTED, text)
    return text


class RedactingFormatter(logging.Formatter):
    def __init__(self, secrets: list[str], fmt: str | None = None) -> None:
        super().__init__(fmt)
        self.secrets = secrets

    def format(self, record: logging.LogRecord) -> str:
        base = super().format(record)
        return redact(base, self.secrets)


def configure_logging(settings: Settings) -> None:
    db_password = settings.database_url.hosts()[0].get("password")
    candidates = [
        settings.secret_key.get_secret_value(),
        settings.google.client_secret.get_secret_value(),
        settings.microsoft.client_secret.get_secret_value(),
        settings.github.client_secret.get_secret_value(),
        db_password,
    ]
    secrets = [s for s in candidates if s]
    handler = logging.StreamHandler()
    handler.setFormatter(
        RedactingFormatter(secrets, "%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    level = logging.DEBUG if settings.debug else logging.INFO
    for name in (None, "uvicorn", "uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(name)
        logger.handlers = [handler]
        logger.setLevel(level)
        if name is not None:
            logger.propagate = False

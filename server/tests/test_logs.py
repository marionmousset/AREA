import io
import logging

import pytest

from app.core.config import Settings
from app.core.log import REDACTED, RedactingFormatter, configure_logging, redact


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        ("postgresql+psycopg://user:p4ssw0rd@db:5432/area", "p4ssw0rd"),
        ("Authorization: Bearer abc.def-ghi_123==", "abc.def-ghi_123"),
        ("login failed for password=hunter2", "hunter2"),
        ('{"client_secret": "very-secret-value"}', "very-secret-value"),
        ("GET /callback?code=1&access_token=xyz789 HTTP/1.1", "xyz789"),
        ("API_KEY = 'k-123456'", "k-123456"),
    ],
)
def test_redact_patterns(text: str, secret: str) -> None:
    result = redact(text, [])
    assert secret not in result
    assert REDACTED in result


def test_redact_keeps_the_rest_of_the_line() -> None:
    result = redact("GET /callback?code=1&access_token=xyz789", [])
    assert result == f"GET /callback?code=1&access_token={REDACTED}"


def test_redact_known_secret_values() -> None:
    assert redact("the key is s3cr3t-value", ["s3cr3t-value"]) == f"the key is {REDACTED}"


def test_redact_ignores_empty_secrets() -> None:
    # An empty secret must not insert the marker between every character.
    assert redact("nothing to hide", ["", ""]) == "nothing to hide"


def test_redact_longest_secret_first() -> None:
    result = redact("value abcdef", ["abc", "abcdef"])
    assert result == f"value {REDACTED}"


def test_formatter_redacts_message_and_traceback() -> None:
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(RedactingFormatter(["s3cr3t"], "%(levelname)s %(message)s"))
    logger = logging.getLogger("tests.redacting_formatter")
    logger.handlers = [handler]
    logger.propagate = False
    logger.setLevel(logging.INFO)

    logger.info("token=abc and value s3cr3t")
    try:
        raise ValueError("password=hunter2")
    except ValueError:
        logger.exception("boom")

    output = stream.getvalue()
    for leaked in ("abc", "s3cr3t", "hunter2"):
        assert leaked not in output
    assert "Traceback" in output  # the traceback is still there, only redacted


@pytest.fixture
def restore_logging():
    """configure_logging changes process-wide loggers: put them back after the test."""
    names = (None, "uvicorn", "uvicorn.error", "uvicorn.access")
    saved = {
        name: (
            logging.getLogger(name).handlers[:],
            logging.getLogger(name).level,
            logging.getLogger(name).propagate,
        )
        for name in names
    }
    yield
    for name, (handlers, level, propagate) in saved.items():
        logger = logging.getLogger(name)
        logger.handlers = handlers
        logger.setLevel(level)
        logger.propagate = propagate


def test_configure_logging_redacts_settings_secrets(capsys, restore_logging) -> None:
    settings = Settings(
        database_url="postgresql+psycopg://area_app:db-pass-123@db:5432/area",
        secret_key="my-signing-key",
    )
    configure_logging(settings)

    logging.getLogger("app.tests").info("key my-signing-key, db password db-pass-123")
    logging.getLogger("uvicorn.access").info("GET /me?token=abc123")

    err = capsys.readouterr().err
    for leaked in ("my-signing-key", "db-pass-123", "abc123"):
        assert leaked not in err
    assert err.count(REDACTED) >= 3

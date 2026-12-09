from unittest.mock import MagicMock

from sqlalchemy.exc import SQLAlchemyError

from app.api.v1 import health


def test_health(client, monkeypatch):
    monkeypatch.setattr(health, "engine", MagicMock())
    monkeypatch.setattr(health, "get_settings", lambda: MagicMock(smtp_host=None))
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "dependencies": {"database": "ok", "smtp": "not_configured"},
    }


def test_health_reports_database_failure(client, monkeypatch):
    database = MagicMock()
    database.connect.side_effect = SQLAlchemyError("unavailable")
    monkeypatch.setattr(health, "engine", database)
    monkeypatch.setattr(health, "get_settings", lambda: MagicMock(smtp_host=None))

    response = client.get("/api/v1/health")

    assert response.status_code == 503
    assert response.json() == {
        "status": "error",
        "dependencies": {"database": "error", "smtp": "not_configured"},
    }


def test_health_reports_smtp_failure_without_sending_email(client, monkeypatch):
    settings = MagicMock(
        smtp_host="smtp.example.test",
        smtp_port=587,
        smtp_username=None,
        smtp_password=MagicMock(get_secret_value=lambda: ""),
        smtp_starttls=True,
    )
    monkeypatch.setattr(health, "engine", MagicMock())
    monkeypatch.setattr(health, "get_settings", lambda: settings)
    monkeypatch.setattr(
        health.smtplib,
        "SMTP",
        MagicMock(side_effect=OSError("unavailable")),
    )

    response = client.get("/api/v1/health")

    assert response.status_code == 503
    assert response.json() == {
        "status": "error",
        "dependencies": {"database": "ok", "smtp": "error"},
    }


def test_health_checks_smtp_connectivity_without_authenticating(client, monkeypatch):
    settings = MagicMock(
        smtp_host="smtp.example.test",
        smtp_port=587,
        smtp_username="smtp-user",
        smtp_password=MagicMock(get_secret_value=lambda: "smtp-password"),
        smtp_starttls=True,
    )
    smtp = MagicMock()
    smtp_factory = MagicMock()
    smtp_factory.return_value.__enter__.return_value = smtp
    monkeypatch.setattr(health, "engine", MagicMock())
    monkeypatch.setattr(health, "get_settings", lambda: settings)
    monkeypatch.setattr(health.smtplib, "SMTP", smtp_factory)

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "dependencies": {"database": "ok", "smtp": "ok"},
    }
    smtp.login.assert_not_called()
    smtp.send_message.assert_not_called()

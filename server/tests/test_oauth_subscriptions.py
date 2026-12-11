from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.connectors.oauth import OAuthFlowError, get_valid_access_token
from app.core.config import OAuthProvider, Settings, get_settings
from app.core.security import create_access_token
from app.core.token_encryption import decrypt_token, encrypt_token
from app.hooks.oauth_tokens import get_hook_access_token
from app.main import create_app
from app.models import Service, Subscription, User


@pytest.fixture
def oauth_context():
    settings = Settings(
        database_url="postgresql+psycopg://test:test@localhost:5432/test",
        secret_key="a-test-signing-key-with-at-least-32-bytes",  # gitleaks:allow
        google=OAuthProvider(
            client_id="google-client",
            client_secret="google-secret",
            authorization_url="https://accounts.example/authorize",
            token_url="https://accounts.example/token",
            scopes=["https://www.googleapis.com/auth/calendar.events"],
        ),
    )
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    User.__table__.create(engine)
    Service.__table__.create(engine)
    Subscription.__table__.create(engine)
    db = Session(engine)
    user = User(email="oauth@example.com", email_verified_at=datetime.now(UTC))
    db.add_all([user, Service(id="calendar"), Service(id="gmail")])
    db.commit()
    db.refresh(user)
    yield db, settings, user
    db.close()
    engine.dispose()


def _client(db, settings):
    app = create_app(settings)
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_settings] = lambda: settings
    access_token, _ = create_access_token(db.scalar(select(User)).id, settings)
    return TestClient(app), access_token


def test_oauth_environment_credentials_preserve_provider_endpoints(monkeypatch):
    monkeypatch.setenv(
        "AREA_DATABASE_URL",
        "postgresql+psycopg://test:test@localhost:5432/test",
    )
    monkeypatch.setenv(
        "AREA_SECRET_KEY",
        "a-test-signing-key-with-at-least-32-bytes",  # gitleaks:allow
    )
    monkeypatch.setenv("AREA_GOOGLE__CLIENT_ID", "google-client")
    monkeypatch.setenv("AREA_GOOGLE__CLIENT_SECRET", "google-secret")
    monkeypatch.setenv("AREA_MICROSOFT__CLIENT_ID", "microsoft-client")
    monkeypatch.setenv("AREA_MICROSOFT__CLIENT_SECRET", "microsoft-secret")

    settings = Settings(_env_file=None)

    assert settings.google.authorization_url == "https://accounts.google.com/o/oauth2/v2/auth"
    assert settings.google.token_url == "https://oauth2.googleapis.com/token"
    assert settings.google.scopes == ["https://www.googleapis.com/auth/calendar.events"]
    assert (
        settings.microsoft.authorization_url
        == "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
    )
    assert (
        settings.microsoft.token_url == "https://login.microsoftonline.com/common/oauth2/v2.0/token"
    )


def test_authorize_callback_stores_encrypted_tokens(oauth_context, monkeypatch):
    db, settings, user = oauth_context

    class TokenResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "access_token": "provider-access",
                "refresh_token": "provider-refresh",
                "expires_in": 3600,
                "scope": ["https://www.googleapis.com/auth/calendar.events"],
            }

    requests = []

    def fake_post(url, *, data, headers, timeout):
        requests.append((url, data, headers, timeout))
        return TokenResponse()

    monkeypatch.setattr("app.connectors.oauth.httpx.post", fake_post)
    client, access_token = _client(db, settings)

    with client:
        authorization = client.get(
            "/api/v1/subscriptions/calendar/authorize",
            headers={"Authorization": f"Bearer {access_token}"},
            follow_redirects=False,
        )
        authorization_params = parse_qs(urlparse(authorization.headers["location"]).query)
        state = authorization_params["state"][0]
        callback = client.get(
            "/api/v1/subscriptions/calendar/callback",
            params={"code": "authorization-code", "state": state},
            follow_redirects=False,
        )
        listing = client.get(
            "/api/v1/subscriptions",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        stored_subscription = db.scalar(select(Subscription).where(Subscription.user_id == user.id))
        stored_access_token = stored_subscription.access_token
        stored_refresh_token = stored_subscription.refresh_token
        disconnected = client.delete(
            "/api/v1/subscriptions/calendar",
            headers={"Authorization": f"Bearer {access_token}"},
        )

    assert authorization.status_code == 302
    assert callback.status_code == 302
    assert callback.headers["location"] == "mobile://services?connected=calendar"
    assert authorization_params["scope"] == ["https://www.googleapis.com/auth/calendar.events"]
    assert authorization_params["access_type"] == ["offline"]
    assert authorization_params["redirect_uri"] == [
        "http://localhost:8000/api/v1/subscriptions/calendar/callback"
    ]
    assert listing.json()[0]["scopes"] == "https://www.googleapis.com/auth/calendar.events"
    assert disconnected.status_code == 204
    assert stored_access_token is not None
    assert stored_refresh_token is not None
    assert stored_access_token != "provider-access"
    assert stored_refresh_token != "provider-refresh"
    assert decrypt_token(stored_access_token, settings) == "provider-access"
    subscription = db.scalar(select(Subscription).where(Subscription.user_id == user.id))
    assert subscription is None
    assert requests[0][1]["grant_type"] == "authorization_code"


def test_authorize_returns_json_url(oauth_context):
    db, settings, _ = oauth_context
    client, access_token = _client(db, settings)

    with client:
        response = client.get(
            "/api/v1/subscriptions/calendar/authorize",
            params={"format": "json"},
            headers={"Authorization": f"Bearer {access_token}"},
        )

    assert response.status_code == 200
    assert response.json()["url"].startswith("https://accounts.example/authorize?")
    assert parse_qs(urlparse(response.json()["url"]).query)["state"]


def test_gmail_authorization_uses_gmail_readonly_scope(oauth_context):
    db, settings, _ = oauth_context
    client, access_token = _client(db, settings)

    with client:
        response = client.get(
            "/api/v1/subscriptions/gmail/authorize",
            headers={"Authorization": f"Bearer {access_token}"},
            follow_redirects=False,
        )

    params = parse_qs(urlparse(response.headers["location"]).query)
    assert response.status_code == 302
    assert params["scope"] == [
        "https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/gmail.send"
    ]
    assert params["access_type"] == ["offline"]
    assert params["redirect_uri"] == ["http://localhost:8000/api/v1/subscriptions/gmail/callback"]


def test_oauth_callback_rejects_tampered_state(oauth_context):
    db, settings, _ = oauth_context
    client, access_token = _client(db, settings)

    with client:
        authorization = client.get(
            "/api/v1/subscriptions/calendar/authorize",
            headers={"Authorization": f"Bearer {access_token}"},
            follow_redirects=False,
        )
        state = parse_qs(urlparse(authorization.headers["location"]).query)["state"][0]
        response = client.get(
            "/api/v1/subscriptions/calendar/callback",
            params={"code": "authorization-code", "state": f"{state}tampered"},
        )

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_oauth_state"


def test_oauth_callback_treats_empty_error_as_absent(oauth_context):
    db, settings, _ = oauth_context
    client, _ = _client(db, settings)

    with client:
        response = client.get(
            "/api/v1/subscriptions/calendar/callback",
            params={"code": "authorization-code", "state": "invalid", "error": ""},
        )

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_oauth_state"


def test_hook_token_refreshes_expiring_subscription(oauth_context, monkeypatch):
    db, settings, user = oauth_context
    subscription = Subscription(
        user_id=user.id,
        service_id="calendar",
        access_token=encrypt_token("old-access", settings),
        refresh_token=encrypt_token("old-refresh", settings),
        token_expires_at=datetime.now(UTC) - timedelta(seconds=1),
        scopes="https://www.googleapis.com/auth/calendar.events",
    )
    db.add(subscription)
    db.commit()

    class TokenResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "access_token": "new-access",
                "refresh_token": "new-refresh",
                "expires_in": 1800,
            }

    requests = []

    def fake_post(url, *, data, headers, timeout):
        requests.append(data)
        return TokenResponse()

    monkeypatch.setattr("app.connectors.oauth.httpx.post", fake_post)

    token = get_hook_access_token(db, user.id, "calendar", settings)
    db.commit()
    db.refresh(subscription)

    assert token == "new-access"
    assert requests[0]["grant_type"] == "refresh_token"
    assert requests[0]["refresh_token"] == "old-refresh"
    assert decrypt_token(subscription.access_token, settings) == "new-access"
    assert decrypt_token(subscription.refresh_token, settings) == "new-refresh"


def test_hook_token_refresh_requires_reauthorization(oauth_context):
    db, settings, user = oauth_context
    subscription = Subscription(
        user_id=user.id,
        service_id="calendar",
        access_token=encrypt_token("old-access", settings),
        token_expires_at=datetime.now(UTC) - timedelta(seconds=1),
    )
    db.add(subscription)
    db.commit()

    with pytest.raises(OAuthFlowError, match="Reconnect this service"):
        get_valid_access_token(db, user.id, "calendar", settings)

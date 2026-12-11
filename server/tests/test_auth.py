from datetime import UTC, datetime
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.core.email import EmailDeliveryError
from app.core.security import hash_password, verify_password
from app.main import create_app
from app.models import User


@pytest.fixture
def auth_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    User.__table__.create(engine)
    with Session(engine) as db:
        yield db
    engine.dispose()


def capture_confirmation_emails(monkeypatch):
    sent = []
    monkeypatch.setattr(
        "app.api.v1.auth.send_confirmation_email",
        lambda settings, recipient, link: sent.append((recipient, link)),
    )
    return sent


def test_register_creates_unconfirmed_user_with_argon2_hash(auth_db, api_prefix, monkeypatch):
    sent = capture_confirmation_emails(monkeypatch)
    app = create_app()
    app.dependency_overrides[get_db] = lambda: auth_db

    with TestClient(app) as client:
        response = client.post(
            f"{api_prefix}/auth/register",
            json={
                "username": "NewUser",
                "email": "NewUser@example.com",
                "password": "sufficiently-secret",
            },
        )

    assert response.status_code == 202
    body = response.json()
    assert "Check your email" in body["message"]

    user = auth_db.scalar(select(User).where(User.email == "newuser@example.com"))
    assert user is not None
    assert user.email_verified_at is None
    assert user.password_hash.startswith("$argon2")
    assert verify_password("sufficiently-secret", user.password_hash)
    assert sent[0][0] == "newuser@example.com"
    assert "/api/v1/auth/confirm-email?token=" in sent[0][1]


def test_register_rejects_duplicate_username_or_email(auth_db, api_prefix, monkeypatch):
    capture_confirmation_emails(monkeypatch)
    app = create_app()
    app.dependency_overrides[get_db] = lambda: auth_db

    with TestClient(app) as client:
        first_response = client.post(
            f"{api_prefix}/auth/register",
            json={
                "username": "existing",
                "email": "existing@example.com",
                "password": "sufficiently-secret",
            },
        )
        duplicate_response = client.post(
            f"{api_prefix}/auth/register",
            json={
                "username": "existing",
                "email": "another@example.com",
                "password": "sufficiently-secret",
            },
        )
        duplicate_email_response = client.post(
            f"{api_prefix}/auth/register",
            json={
                "username": "different",
                "email": "existing@example.com",
                "password": "sufficiently-secret",
            },
        )

    assert first_response.status_code == 202
    assert duplicate_response.status_code == 409
    assert duplicate_response.json()["code"] == "account_already_exists"
    assert duplicate_email_response.status_code == 409


def test_register_validates_password_and_email(client, api_prefix):
    response = client.post(
        f"{api_prefix}/auth/register",
        json={"username": "validname", "email": "not-an-email", "password": "short"},
    )
    invalid_username_response = client.post(
        f"{api_prefix}/auth/register",
        json={"username": 42, "email": "valid@example.com", "password": "sufficiently-secret"},
    )

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert invalid_username_response.status_code == 422


def test_register_rolls_back_if_confirmation_email_cannot_be_sent(auth_db, api_prefix, monkeypatch):
    def fail_delivery(settings, recipient, link):
        raise EmailDeliveryError("SMTP unavailable")

    monkeypatch.setattr("app.api.v1.auth.send_confirmation_email", fail_delivery)

    with create_auth_client(auth_db) as client:
        response = client.post(
            f"{api_prefix}/auth/register",
            json={
                "username": "unsent",
                "email": "unsent@example.com",
                "password": "sufficiently-secret",
            },
        )

    assert response.status_code == 503
    assert auth_db.scalar(select(User).where(User.email == "unsent@example.com")) is None


def test_confirmation_link_requires_user_action_and_enables_login(auth_db, api_prefix, monkeypatch):
    sent = capture_confirmation_emails(monkeypatch)

    with create_auth_client(auth_db) as client:
        registration = client.post(
            f"{api_prefix}/auth/register",
            json={
                "username": "confirmme",
                "email": "confirm@example.com",
                "password": "sufficiently-secret",
            },
        )
        token = parse_qs(urlparse(sent[0][1]).query)["token"][0]

        before_confirmation = client.post(
            f"{api_prefix}/auth/login",
            json={
                "identifier": "confirmme",
                "password": "sufficiently-secret",
                "client": "mobile",
            },
        )
        email_scanner_visit = client.get(
            f"{api_prefix}/auth/confirm-email",
            params={"token": token},
        )
        still_unconfirmed = (
            auth_db.scalar(
                select(User).where(User.email == "confirm@example.com")
            ).email_verified_at
            is None
        )
        confirmation = client.post(
            f"{api_prefix}/auth/confirm-email",
            data={"token": token},
        )
        login = client.post(
            f"{api_prefix}/auth/login",
            json={
                "identifier": "confirm@example.com",
                "password": "sufficiently-secret",
                "client": "mobile",
            },
        )

    assert registration.status_code == 202
    assert before_confirmation.status_code == 403
    assert email_scanner_visit.status_code == 200
    assert still_unconfirmed
    assert confirmation.status_code == 200
    assert login.status_code == 200


def test_resend_confirmation_has_cooldown_and_generic_response(auth_db, api_prefix, monkeypatch):
    sent = capture_confirmation_emails(monkeypatch)
    user = User(
        username="pending",
        email="pending@example.com",
        password_hash=hash_password("correct-password"),
    )
    auth_db.add(user)
    auth_db.commit()

    with create_auth_client(auth_db) as client:
        first = client.post(
            f"{api_prefix}/auth/resend-confirmation",
            json={"email": "pending@example.com"},
        )
        second = client.post(
            f"{api_prefix}/auth/resend-confirmation",
            json={"email": "pending@example.com"},
        )
        unknown = client.post(
            f"{api_prefix}/auth/resend-confirmation",
            json={"email": "unknown@example.com"},
        )

    assert first.status_code == second.status_code == unknown.status_code == 202
    assert first.json() == second.json() == unknown.json()
    assert len(sent) == 1


def create_auth_client(db):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


def create_user(db, username="testuser", email="test@example.com", password="correct-password"):
    user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
        email_verified_at=datetime.now(UTC),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_web_login_sets_http_only_cookie_and_session_logout(auth_db, api_prefix):
    create_user(auth_db)

    with create_auth_client(auth_db) as client:
        login = client.post(
            f"{api_prefix}/auth/login",
            json={
                "identifier": "TESTUSER",
                "password": "correct-password",
                "client": "web",
            },
        )

        assert login.status_code == 200
        assert "access_token" not in login.json()
        cookie = login.cookies.get("area_session")
        assert cookie
        set_cookie = login.headers["set-cookie"].lower()
        assert "httponly" in set_cookie
        assert "samesite=lax" in set_cookie
        assert client.get(f"{api_prefix}/auth/me").json()["username"] == "testuser"

        logout = client.post(f"{api_prefix}/auth/logout")
        assert logout.status_code == 204
        assert client.get(f"{api_prefix}/auth/me").status_code == 401


def test_mobile_login_returns_bearer_token(auth_db, api_prefix):
    create_user(auth_db)

    with create_auth_client(auth_db) as client:
        login = client.post(
            f"{api_prefix}/auth/login",
            json={
                "identifier": "test@example.com",
                "password": "correct-password",
                "client": "mobile",
            },
        )

        assert login.status_code == 200
        body = login.json()
        assert body["token_type"] == "bearer"
        assert body["expires_in"] > 0
        assert "area_session" not in login.cookies

        session = client.get(
            f"{api_prefix}/auth/me",
            headers={"Authorization": f"Bearer {body['access_token']}"},
        )
        assert session.status_code == 200
        assert session.json()["email"] == "test@example.com"


def test_login_rejects_bad_password_and_disabled_user(auth_db, api_prefix):
    user = create_user(auth_db)
    with create_auth_client(auth_db) as client:
        bad_password = client.post(
            f"{api_prefix}/auth/login",
            json={
                "identifier": "testuser",
                "password": "wrong-password",
                "client": "mobile",
            },
        )
        user.disabled_at = datetime.now(UTC)
        auth_db.commit()
        disabled_user = client.post(
            f"{api_prefix}/auth/login",
            json={
                "identifier": "testuser",
                "password": "correct-password",
                "client": "mobile",
            },
        )

    assert bad_password.status_code == 401
    assert bad_password.json()["code"] == "invalid_credentials"
    assert disabled_user.status_code == 401


def test_login_rejects_nul_identifier(auth_db, api_prefix):
    with create_auth_client(auth_db) as client:
        response = client.post(
            f"{api_prefix}/auth/login",
            json={
                "identifier": "\x00",
                "password": "correct-password",
                "client": "mobile",
            },
        )

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


def test_login_rejects_unconfirmed_account(auth_db, api_prefix):
    user = create_user(auth_db)
    user.email_verified_at = None
    auth_db.commit()

    with create_auth_client(auth_db) as client:
        response = client.post(
            f"{api_prefix}/auth/login",
            json={
                "identifier": "testuser",
                "password": "correct-password",
                "client": "mobile",
            },
        )

    assert response.status_code == 403
    assert response.json()["code"] == "email_not_confirmed"


def test_session_requires_valid_credentials(client, api_prefix):
    response = client.get(f"{api_prefix}/auth/me")

    assert response.status_code == 401

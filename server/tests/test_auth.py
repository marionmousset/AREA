from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.core.security import hash_password, verify_password
from app.main import create_app
from app.models import Role, User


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


def test_register_creates_user_with_argon2_hash(auth_db, api_prefix):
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

    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "newuser"
    assert body["email"] == "newuser@example.com"
    assert body["role"] == Role.USER
    assert "password_hash" not in body

    user = auth_db.scalar(select(User).where(User.email == "newuser@example.com"))
    assert user is not None
    assert user.password_hash.startswith("$argon2")
    assert verify_password("sufficiently-secret", user.password_hash)


def test_register_rejects_duplicate_username_or_email(auth_db, api_prefix):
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

    assert first_response.status_code == 201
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


def create_auth_client(db):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


def create_user(db, username="testuser", email="test@example.com", password="correct-password"):
    user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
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


def test_session_requires_valid_credentials(client, api_prefix):
    response = client.get(f"{api_prefix}/auth/me")

    assert response.status_code == 401

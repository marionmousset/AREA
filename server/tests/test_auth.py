import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.core.security import verify_password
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

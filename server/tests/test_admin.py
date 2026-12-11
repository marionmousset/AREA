from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.main import create_app
from app.models import Role, User


@pytest.fixture
def admin_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    User.__table__.create(engine)
    with Session(engine) as db:
        yield db
    engine.dispose()


def make_user(db, email, *, role=Role.USER, disabled=False):
    user = User(
        username=email.split("@")[0],
        email=email,
        password_hash=hash_password("sufficiently-secret"),
        role=role,
        email_verified_at=datetime.now(UTC),
        disabled_at=datetime.now(UTC) if disabled else None,
    )
    db.add(user)
    db.commit()
    return user


def get_users(db, api_prefix, user=None):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    headers = {}
    if user is not None:
        token, _ = create_access_token(user.id, get_settings())
        headers["Authorization"] = f"Bearer {token}"
    with TestClient(app) as client:
        return client.get(f"{api_prefix}/admin/users", headers=headers)


def test_list_users_requires_authentication(admin_db, api_prefix):
    response = get_users(admin_db, api_prefix)

    assert response.status_code == 401
    assert response.json()["code"] == "authentication_required"


def test_list_users_forbidden_for_regular_user(admin_db, api_prefix):
    user = make_user(admin_db, "user@example.com")

    response = get_users(admin_db, api_prefix, user)

    assert response.status_code == 403
    assert response.json()["code"] == "admin_required"


def test_list_users_rejects_disabled_admin(admin_db, api_prefix):
    admin = make_user(admin_db, "admin@example.com", role=Role.ADMIN, disabled=True)

    response = get_users(admin_db, api_prefix, admin)

    assert response.status_code == 401


def test_admin_lists_all_users_including_disabled(admin_db, api_prefix):
    admin = make_user(admin_db, "admin@example.com", role=Role.ADMIN)
    make_user(admin_db, "active@example.com")
    make_user(admin_db, "disabled@example.com", disabled=True)

    response = get_users(admin_db, api_prefix, admin)

    assert response.status_code == 200
    users = {user["email"]: user for user in response.json()}
    assert set(users) == {"admin@example.com", "active@example.com", "disabled@example.com"}
    assert users["admin@example.com"]["role"] == "admin"
    assert users["active@example.com"]["disabled_at"] is None
    assert users["disabled@example.com"]["disabled_at"] is not None
    assert all("password_hash" not in user for user in users.values())

from sqlalchemy import func, select

from app.core.security import verify_password
from app.models import Role, Service, User
from app.seed import SERVICE_IDS, seed_admin, seed_services


def test_seed_services_is_idempotent(db):
    """Relancer le seed ne duplique pas les services."""
    seed_services(db)
    seed_services(db)
    assert db.scalar(select(func.count()).select_from(Service)) == len(SERVICE_IDS)


def test_seed_admin_creates_admin_with_hashed_password(db):
    """L'admin est créé avec le rôle admin et un mot de passe haché, jamais en clair."""
    seed_admin(db, "seed-test@area.dev", "s3cret")
    admin = db.scalar(select(User).where(User.email == "seed-test@area.dev"))
    assert admin.role == Role.ADMIN
    assert admin.email_verified_at is not None
    assert admin.password_hash != "s3cret"
    assert verify_password("s3cret", admin.password_hash)


def test_seed_admin_does_not_overwrite_existing_password(db):
    """Relancer le seed ne réécrit pas le mot de passe d'un admin existant."""
    seed_admin(db, "seed-test@area.dev", "first")
    seed_admin(db, "seed-test@area.dev", "second")
    admin = db.scalar(select(User).where(User.email == "seed-test@area.dev"))
    assert verify_password("first", admin.password_hash)

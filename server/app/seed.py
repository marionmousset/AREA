from datetime import UTC, datetime

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import Role, Service, User

SERVICE_IDS = ["calendar", "gmail", "outlook", "weather", "league_of_legends", "github"]


class SeedSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AREA_", env_file=".env", extra="ignore")

    admin_email: str
    admin_password: SecretStr


def seed_services(db: Session) -> None:
    stmt = insert(Service).values([{"id": service_id} for service_id in SERVICE_IDS])
    db.execute(stmt.on_conflict_do_nothing(index_elements=["id"]))


def seed_admin(db: Session, email: str, password: str) -> None:
    if db.scalar(select(User).where(User.email == email)):
        print(f"Admin [{email}] already exists, so skipped")
        return
    db.add(
        User(
            email=email,
            password_hash=hash_password(password),
            role=Role.ADMIN,
            email_verified_at=datetime.now(UTC),
        )
    )
    print(f"Admin [{email}] created")


def main() -> None:
    settings = SeedSettings()
    with SessionLocal() as db:
        seed_services(db)
        seed_admin(db, settings.admin_email, settings.admin_password.get_secret_value())
        db.commit()


if __name__ == "__main__":
    main()

import uuid

from sqlalchemy.orm import Session

from app.connectors.oauth import get_valid_access_token
from app.core.config import Settings, get_settings


def get_hook_access_token(
    db: Session,
    user_id: uuid.UUID,
    service_id: str,
    settings: Settings | None = None,
) -> str:
    """Return a delegated token, refreshing it before a hook uses an expired credential."""
    return get_valid_access_token(db, user_id, service_id, settings or get_settings())

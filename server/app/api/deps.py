from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.engine.registry import NodeRegistry


def get_registry(request: Request) -> NodeRegistry:
    return request.app.state.registry


SettingsDep = Annotated[Settings, Depends(get_settings)]
DbDep = Annotated[Session, Depends(get_db)]
RegistryDep = Annotated[NodeRegistry, Depends(get_registry)]

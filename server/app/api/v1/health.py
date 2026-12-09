import logging
import smtplib
import ssl
from typing import Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.db.session import engine

router = APIRouter(prefix="/health", tags=["health"])
logger = logging.getLogger(__name__)

DependencyStatus = Literal["ok", "error", "not_configured"]


class HealthResponse(BaseModel):
    status: Literal["ok", "error"]
    dependencies: dict[str, DependencyStatus]


@router.get("", response_model=HealthResponse)
def health(response: Response) -> HealthResponse:
    dependencies: dict[str, DependencyStatus] = {}

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.warning("Database health check failed")
        dependencies["database"] = "error"
    else:
        dependencies["database"] = "ok"

    settings = get_settings()
    if not settings.smtp_host:
        dependencies["smtp"] = "not_configured"
    elif bool(settings.smtp_username) != bool(settings.smtp_password.get_secret_value()):
        logger.warning("SMTP health check failed: credentials are incomplete")
        dependencies["smtp"] = "error"
    else:
        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=3) as smtp:
                smtp.ehlo()
                if settings.smtp_starttls:
                    smtp.starttls(context=ssl.create_default_context())
                    smtp.ehlo()
        except (OSError, smtplib.SMTPException):
            logger.warning("SMTP health check failed")
            dependencies["smtp"] = "error"
        else:
            dependencies["smtp"] = "ok"

    status: Literal["ok", "error"] = (
        "error" if "error" in dependencies.values() else "ok"
    )
    if status == "error":
        response.status_code = 503
    return HealthResponse(status=status, dependencies=dependencies)

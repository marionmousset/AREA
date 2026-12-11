import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.engine.validation import WorkflowValidationError
from app.schemas.errors import ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Raise this from routes and services. It is rendered as an ErrorResponse."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.headers = headers


def _response(
    status_code: int, body: ErrorResponse, headers: dict[str, str] | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=body.model_dump(exclude_none=True),
        headers=headers,
    )


async def _app_error(_: Request, exc: AppError) -> JSONResponse:
    return _response(
        exc.status_code, ErrorResponse(code=exc.code, message=exc.message), exc.headers
    )


async def _http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    # Covers FastAPI's own errors too: unknown route (404), wrong method (405)...
    phrase = HTTPStatus(exc.status_code).phrase
    message = exc.detail if isinstance(exc.detail, str) else phrase
    code = phrase.lower().replace(" ", "_")
    return _response(
        exc.status_code, ErrorResponse(code=code, message=message), dict(exc.headers or {})
    )


async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    # Only the location and the message: the submitted value is never echoed back
    # (it could be a password or a token).
    details = [
        ErrorDetail(field=".".join(str(p) for p in err["loc"]), message=err["msg"])
        for err in exc.errors()
    ]
    return _response(
        422,
        ErrorResponse(
            code="validation_error", message="Request validation failed.", details=details
        ),
    )


async def _workflow_validation_error(_: Request, exc: WorkflowValidationError) -> JSONResponse:
    # le workflow a la bonne forme mais ne correspond pas au registre : 422 avec chaque erreur
    details = [ErrorDetail(field=e["field"], message=e["message"]) for e in exc.errors]
    return _response(
        422,
        ErrorResponse(code="invalid_workflow", message="Workflow is invalid.", details=details),
    )


async def _unhandled_error(_: Request, exc: Exception) -> JSONResponse:
    # Full details go to the server log only, never to the client.
    logger.exception("Unhandled error", exc_info=exc)
    return _response(500, ErrorResponse(code="internal_error", message="Unexpected server error."))


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(WorkflowValidationError, _workflow_validation_error)
    app.add_exception_handler(Exception, _unhandled_error)

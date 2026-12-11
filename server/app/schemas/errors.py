from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ErrorDetail(BaseModel):
    field: str = Field(description="Dotted path of the faulty input, e.g. 'body.email'")
    message: str


class ErrorResponse(BaseModel):
    """The only error body the API ever returns."""

    code: str = Field(description="Stable, machine-readable identifier clients can switch on")
    message: str = Field(description="Human-readable explanation, safe to display")
    details: list[ErrorDetail] | None = Field(
        default=None, description="Per-field problems (validation errors only)"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"code": "workflow_not_found", "message": "Workflow 42 does not exist."}]
        }
    )


_DESCRIPTIONS = {
    400: "Bad request",
    401: "Authentication required or invalid credentials",
    403: "Forbidden",
    404: "Resource not found",
    409: "Conflict with the current state of the resource",
    422: "Request validation failed",
    429: "Too many requests",
    502: "The upstream service returned an invalid response",
    503: "Temporary service unavailable",
    500: "Unexpected server error",
}


def error_responses(*statuses: int) -> dict[int | str, dict[str, Any]]:
    """Build a `responses=` mapping that documents ErrorResponse for each status."""
    return {
        s: {
            "model": ErrorResponse,
            "description": _DESCRIPTIONS[s],
            "content": {
                "application/json": {
                    "schema": {"$ref": "#/components/schemas/ErrorResponse"}
                }
            },
        }
        for s in statuses
    }


# Declared once on the FastAPI app: appears on every route of the OpenAPI description.
COMMON_RESPONSES = error_responses(422, 500)

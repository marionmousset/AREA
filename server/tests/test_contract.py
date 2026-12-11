import schemathesis

from app.main import create_app

schema = schemathesis.openapi.from_asgi("/openapi.json", app=create_app())


@schema.parametrize()
def test_openapi_contract(case, db_engine):
    excluded_checks = []

    if case.operation.path == "/api/v1/auth/register":
        # The 503 response is documented and represents an unavailable SMTP dependency.
        excluded_checks.append(schemathesis.checks.not_a_server_error)

    if case.operation.path in {
        "/api/v1/auth/register",
        "/api/v1/auth/resend-confirmation",
        "/api/v1/auth/confirm-email",
        "/api/v1/subscriptions/{service_id}/callback",
    }:
        # OpenAPI cannot express these domain-specific semantic constraints.
        excluded_checks.append(schemathesis.checks.positive_data_acceptance)

    case.call_and_validate(excluded_checks=excluded_checks)

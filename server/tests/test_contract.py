import schemathesis

from app.main import create_app

schema = schemathesis.openapi.from_asgi("/openapi.json", app=create_app())


@schema.parametrize()
def test_openapi_contract(case, db_engine):
    case.call_and_validate()

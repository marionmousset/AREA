import pytest
from sqlalchemy.orm import Session

from app.db.session import engine


@pytest.fixture
def db():
    with engine.connect() as conn:
        outer = conn.begin()
        session = Session(bind=conn, join_transaction_mode="create_savepoint")
        yield session
        session.close()
        outer.rollback()
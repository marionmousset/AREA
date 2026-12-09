"""preserve existing account access and track confirmation email sends

Revision ID: b68358b17f42
Revises: a14f6b8c2e90
Create Date: 2026-12-09 18:15:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b68358b17f42"
down_revision: str | Sequence[str] | None = "a14f6b8c2e90"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("confirmation_email_sent_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.execute(
        sa.text(
            "UPDATE users "
            "SET email_verified_at = COALESCE(created_at, CURRENT_TIMESTAMP) "
            "WHERE email_verified_at IS NULL"
        )
    )


def downgrade() -> None:
    op.drop_column("users", "confirmation_email_sent_at")

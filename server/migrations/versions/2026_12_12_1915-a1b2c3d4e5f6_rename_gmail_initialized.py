"""rename gmail initialized state to trigger initialized

Revision ID: a1b2c3d4e5f6
Revises: c9b4d1cb8474
Create Date: 2026-12-12 19:15:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "a1b2c3d4e5f6"
down_revision: str | Sequence[str] | None = "c9b4d1cb8474"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column(
        "workflows",
        "gmail_initialized",
        new_column_name="trigger_initialized",
    )


def downgrade() -> None:
    op.alter_column(
        "workflows",
        "trigger_initialized",
        new_column_name="gmail_initialized",
    )

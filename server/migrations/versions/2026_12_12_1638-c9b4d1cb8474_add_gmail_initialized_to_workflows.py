"""add gmail initialized state to workflows

Revision ID: c9b4d1cb8474
Revises: b68358b17f42
Create Date: 2026-12-12 16:38:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c9b4d1cb8474"
down_revision: str | Sequence[str] | None = "b68358b17f42"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "workflows",
        sa.Column(
            "gmail_initialized",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("workflows", "gmail_initialized")

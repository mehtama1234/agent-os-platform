"""add retention clock to VaultOps case exposure reservations

Revision ID: 2a4c6e8b0d1f
Revises: f01d9a7c2e46
Create Date: 2026-12-06
"""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = "2a4c6e8b0d1f"
down_revision = "f01d9a7c2e46"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "vaultops_case_exposures",
        sa.Column("created_at", sa.String(40), nullable=True),
    )
    # Existing reservations begin their retention clock at this migration's
    # adoption time; the migration does not invent historical timestamps.
    op.execute(
        sa.text("UPDATE vaultops_case_exposures SET created_at = :adopted_at")
        .bindparams(adopted_at=datetime.now(timezone.utc).isoformat())
    )

def downgrade() -> None:
    op.drop_column("vaultops_case_exposures", "created_at")

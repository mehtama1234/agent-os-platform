"""add target identity to provider deletion evidence"""

from alembic import op
import sqlalchemy as sa


revision = "5d2a9c7e1f40"
down_revision = "2a4c6e8b0d1f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "provider_deletion_evidence",
        sa.Column("target_type", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "provider_deletion_evidence",
        sa.Column("target_id_sha256", sa.String(length=64), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("provider_deletion_evidence", "target_id_sha256")
    op.drop_column("provider_deletion_evidence", "target_type")

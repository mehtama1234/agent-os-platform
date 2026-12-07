"""add payload purge tombstones to trajectory and split stores"""

from alembic import op
import sqlalchemy as sa


revision = "e89f6c1a2b34"
down_revision = "6f0b9d2c8a41"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "trajectory_manifests",
        sa.Column("purged_at", sa.String(), nullable=True),
    )
    op.add_column(
        "trajectory_splits",
        sa.Column("purged_at", sa.String(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("trajectory_splits", "purged_at")
    op.drop_column("trajectory_manifests", "purged_at")

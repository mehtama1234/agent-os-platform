"""allow tenant-scoped TITO payload erasure with no-resample tombstones"""

from alembic import op
import sqlalchemy as sa


revision = "2d6a9f4c81b3"
down_revision = "f3c8a1d90247"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tito_turns", sa.Column("purged_at", sa.String(), nullable=True))
    op.add_column(
        "tito_completion_requests",
        sa.Column("purged_at", sa.String(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("tito_completion_requests", "purged_at")
    op.drop_column("tito_turns", "purged_at")

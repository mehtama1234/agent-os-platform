"""retain typed source bindings in training invalidation evidence"""

from alembic import op
import sqlalchemy as sa


revision = "b17f8c2d4a90"
down_revision = "9c41b7e2d6a0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "training_invalidations",
        sa.Column(
            "source_kind",
            sa.String(length=32),
            nullable=False,
            server_default="journal_run",
        ),
    )
    op.add_column(
        "training_invalidations",
        sa.Column("retention_grant_id", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "training_invalidations",
        sa.Column("source_binding_sha256", sa.String(length=64), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("training_invalidations", "source_binding_sha256")
    op.drop_column("training_invalidations", "retention_grant_id")
    op.drop_column("training_invalidations", "source_kind")

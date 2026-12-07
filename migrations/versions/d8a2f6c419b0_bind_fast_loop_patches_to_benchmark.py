"""Record the exact synthetic benchmark lineage for Fast-Loop patches."""

from alembic import op
import sqlalchemy as sa


revision = "d8a2f6c419b0"
down_revision = "c1e8a7d4f209"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "fast_loop_patches",
        sa.Column("evaluation_source_ref", sa.String(length=128), nullable=True),
    )
    op.add_column(
        "fast_loop_patches",
        sa.Column("evaluation_source_sha256", sa.String(length=64), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("fast_loop_patches", "evaluation_source_sha256")
    op.drop_column("fast_loop_patches", "evaluation_source_ref")

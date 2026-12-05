"""Record independent review of ambiguous TITO provider calls."""

from alembic import op
import sqlalchemy as sa


revision = "f7c1a9d3e520"
down_revision = "2b7d1e9a4c60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tito_provider_calls", sa.Column("review_operator", sa.String(), nullable=True))
    op.add_column(
        "tito_provider_calls",
        sa.Column("review_evidence_sha256", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "tito_provider_calls",
        sa.Column("review_disposition", sa.String(length=40), nullable=True),
    )
    op.add_column("tito_provider_calls", sa.Column("reviewed_at", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("tito_provider_calls", "reviewed_at")
    op.drop_column("tito_provider_calls", "review_disposition")
    op.drop_column("tito_provider_calls", "review_evidence_sha256")
    op.drop_column("tito_provider_calls", "review_operator")

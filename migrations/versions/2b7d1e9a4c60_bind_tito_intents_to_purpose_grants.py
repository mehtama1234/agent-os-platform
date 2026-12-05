"""Bind durable TITO completion intents to their exact purpose grants."""

from alembic import op
import sqlalchemy as sa


revision = "2b7d1e9a4c60"
down_revision = "1d7c5a9e4b31"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "tito_completion_requests",
        sa.Column("purpose_grant_bindings", sa.JSON(), nullable=True),
    )
    op.create_index(
        "ix_tito_completion_pending",
        "tito_completion_requests",
        ["tenant_id", "status", "purged_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_tito_completion_pending", table_name="tito_completion_requests")
    op.drop_column("tito_completion_requests", "purpose_grant_bindings")

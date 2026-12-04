"""audit safe operator resolution of ambiguous TITO calls"""

from alembic import op
import sqlalchemy as sa

revision = "e2f6b8309a1c"
down_revision = "d7a4c91e2b63"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tito_provider_calls", sa.Column("resolution_operator", sa.String(), nullable=True))
    op.add_column("tito_provider_calls", sa.Column("resolution_reason", sa.String(), nullable=True))
    op.add_column("tito_provider_calls", sa.Column("resolved_at", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("tito_provider_calls", "resolved_at")
    op.drop_column("tito_provider_calls", "resolution_reason")
    op.drop_column("tito_provider_calls", "resolution_operator")

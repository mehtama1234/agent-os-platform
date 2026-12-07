"""bind purpose use receipts to source families"""

from alembic import op
import sqlalchemy as sa


revision = "6a31d8f4c2b0"
down_revision = "5d2a9c7e1f40"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "purpose_consent_uses",
        sa.Column("source_family_id", sa.String(length=256), nullable=True),
    )
    op.create_index(
        "ix_purpose_consent_uses_family",
        "purpose_consent_uses",
        ["tenant_id", "source_family_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_purpose_consent_uses_family", table_name="purpose_consent_uses"
    )
    op.drop_column("purpose_consent_uses", "source_family_id")

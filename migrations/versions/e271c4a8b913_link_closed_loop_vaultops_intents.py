"""Link Closed-Loop dispatch intents to durable VaultOps ledger entries."""

from alembic import op
import sqlalchemy as sa


revision = "e271c4a8b913"
down_revision = "d104ed3c7a91"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "closed_loop_execution_intents",
        sa.Column("vaultops_idempotency_key", sa.String(length=128), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("closed_loop_execution_intents", "vaultops_idempotency_key")

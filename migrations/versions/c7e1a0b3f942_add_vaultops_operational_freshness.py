"""Persist tenant-scoped VaultOps import and review-queue freshness."""

from alembic import op
import sqlalchemy as sa


revision = "c7e1a0b3f942"
down_revision = "91b4e07a6c2d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "vaultops_operational_health",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("tickets_exported_at", sa.String(length=40), nullable=False),
        sa.Column("billing_exported_at", sa.String(length=40), nullable=False),
        sa.Column("pending_review_count", sa.Integer(), nullable=False),
        sa.Column("oldest_review_updated_at", sa.String(length=40), nullable=True),
        sa.Column("recorded_at", sa.String(length=40), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "vaultops_operational_health" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "vaultops_operational_health" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "vaultops_operational_health" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP POLICY IF EXISTS tenant_isolation ON "vaultops_operational_health"'
        )
    op.drop_table("vaultops_operational_health")

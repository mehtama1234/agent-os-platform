"""Add transactionally locked cumulative refund cap reservations."""

from alembic import op
import sqlalchemy as sa

revision = "8b63f0c8a21d"
down_revision = "7a8d90c12f31"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "vaultops_charge_caps",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("merchant_id", sa.String(), nullable=False),
        sa.Column("charge_id", sa.String(), nullable=False),
        sa.Column("cap_cents", sa.Integer(), nullable=False),
        sa.Column("baseline_cents", sa.Integer(), nullable=False),
        sa.Column("reserved_cents", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "merchant_id", "charge_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "vaultops_charge_caps" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "vaultops_charge_caps" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "vaultops_charge_caps" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "vaultops_charge_caps"')
    op.drop_table("vaultops_charge_caps")

"""Add tenant-scoped VaultOps write stop controls and audit events."""

from alembic import op
import sqlalchemy as sa


revision = "4b91e5a7c3d2"
down_revision = "3a6d8f21c4b0"
branch_labels = None
depends_on = None


def _enable_tenant_rls(table: str) -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
    op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
    op.execute(
        f'CREATE POLICY tenant_isolation ON "{table}" '
        "USING (tenant_id = current_setting('app.tenant_id', true)) "
        "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
    )


def upgrade() -> None:
    op.create_table(
        "vaultops_write_controls",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("disabled", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.Column("updated_by", sa.String(), nullable=False),
        sa.Column("reason", sa.String(length=512), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id"),
    )
    op.create_table(
        "vaultops_write_control_events",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("event_id", sa.String(length=32), nullable=False),
        sa.Column("disabled", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("actor", sa.String(), nullable=False),
        sa.Column("reason", sa.String(length=512), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "event_id"),
    )
    _enable_tenant_rls("vaultops_write_controls")
    _enable_tenant_rls("vaultops_write_control_events")


def downgrade() -> None:
    for table in ("vaultops_write_control_events", "vaultops_write_controls"):
        if op.get_bind().dialect.name == "postgresql":
            op.execute(f'DROP POLICY IF EXISTS tenant_isolation ON "{table}"')
        op.drop_table(table)

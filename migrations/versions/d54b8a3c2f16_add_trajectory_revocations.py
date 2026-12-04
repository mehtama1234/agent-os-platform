"""persist tenant-scoped trajectory revocation events"""

from alembic import op
import sqlalchemy as sa


revision = "d54b8a3c2f16"
down_revision = "c31f9e2a10b7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "trajectory_revocations",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("trajectory_id", sa.String(), nullable=False),
        sa.Column("revoked_at", sa.String(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("revoked_by", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "trajectory_id"],
            ["trajectory_manifests.tenant_id", "trajectory_manifests.trajectory_id"],
        ),
        sa.PrimaryKeyConstraint("tenant_id", "trajectory_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "trajectory_revocations" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "trajectory_revocations" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "trajectory_revocations" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "trajectory_revocations"')
    op.drop_table("trajectory_revocations")

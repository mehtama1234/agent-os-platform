"""persist tenant-scoped grouped split manifests"""

from alembic import op
import sqlalchemy as sa


revision = "c31f9e2a10b7"
down_revision = "b18ca5e4f90d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "trajectory_splits",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("split_id", sa.String(), nullable=False),
        sa.Column("manifest_sha256", sa.String(length=64), nullable=False),
        sa.Column("split_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "split_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "trajectory_splits" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "trajectory_splits" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "trajectory_splits" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "trajectory_splits"')
    op.drop_table("trajectory_splits")

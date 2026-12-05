"""persist tenant-scoped proposed trajectory manifests"""

from alembic import op
import sqlalchemy as sa


revision = "b18ca5e4f90d"
down_revision = "a648c3ef109d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "trajectory_manifests",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("trajectory_id", sa.String(), nullable=False),
        sa.Column("manifest_sha256", sa.String(length=64), nullable=False),
        sa.Column("manifest_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "trajectory_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "trajectory_manifests" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "trajectory_manifests" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "trajectory_manifests" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "trajectory_manifests"')
    op.drop_table("trajectory_manifests")

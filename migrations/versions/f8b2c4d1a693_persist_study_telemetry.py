"""Persist tenant-scoped pilot study counters."""

from alembic import op
import sqlalchemy as sa


revision = "f8b2c4d1a693"
down_revision = "d54b8a3c2f16"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "study_telemetry",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("event", sa.String(), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("tenant_id", "event"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "study_telemetry" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "study_telemetry" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "study_telemetry" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "study_telemetry"')
    op.drop_table("study_telemetry")

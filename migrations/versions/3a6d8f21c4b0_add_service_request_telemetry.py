"""Persist bounded tenant-scoped request SLO aggregates."""

from alembic import op
import sqlalchemy as sa


revision = "3a6d8f21c4b0"
down_revision = "f8b2c4d1a693"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "service_request_telemetry",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("route", sa.String(length=256), nullable=False),
        sa.Column("minute_bucket", sa.Integer(), nullable=False),
        sa.Column("request_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duration_ms_total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duration_ms_max", sa.Integer(), nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("tenant_id", "route", "minute_bucket"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "service_request_telemetry" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "service_request_telemetry" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "service_request_telemetry" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP POLICY IF EXISTS tenant_isolation ON "service_request_telemetry"'
        )
    op.drop_table("service_request_telemetry")

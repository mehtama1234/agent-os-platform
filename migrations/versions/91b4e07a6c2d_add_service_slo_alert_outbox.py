"""Add tenant-scoped SLO alert state and delivery outbox."""

from alembic import op
import sqlalchemy as sa


revision = "91b4e07a6c2d"
down_revision = "2d6a9f4c81b3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "service_slo_alert_state",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("updated_at", sa.String(length=40), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id"),
    )
    op.create_table(
        "service_slo_alert_outbox",
        sa.Column("event_id", sa.String(length=32), nullable=False),
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.String(length=40), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("next_attempt_at", sa.String(length=40), nullable=False),
        sa.Column("lease_until", sa.String(length=40), nullable=True),
        sa.Column("delivered_at", sa.String(length=40), nullable=True),
        sa.Column("last_error_code", sa.String(length=64), nullable=True),
        sa.PrimaryKeyConstraint("event_id"),
    )
    op.create_index(
        "ix_service_slo_alert_outbox_delivery",
        "service_slo_alert_outbox",
        ["tenant_id", "delivered_at", "next_attempt_at"],
    )
    if op.get_bind().dialect.name == "postgresql":
        for table in ("service_slo_alert_state", "service_slo_alert_outbox"):
            op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
            op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
            op.execute(
                f'CREATE POLICY tenant_isolation ON "{table}" '
                "USING (tenant_id = current_setting('app.tenant_id', true)) "
                "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
            )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        for table in ("service_slo_alert_outbox", "service_slo_alert_state"):
            op.execute(f'DROP POLICY IF EXISTS tenant_isolation ON "{table}"')
    op.drop_index(
        "ix_service_slo_alert_outbox_delivery",
        table_name="service_slo_alert_outbox",
    )
    op.drop_table("service_slo_alert_outbox")
    op.drop_table("service_slo_alert_state")

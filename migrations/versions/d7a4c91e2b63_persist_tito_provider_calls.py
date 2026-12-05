"""persist idempotent upstream TITO call results"""

from alembic import op
import sqlalchemy as sa


revision = "d7a4c91e2b63"
down_revision = "5c28d1e6a904"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tito_provider_calls",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("request_id", sa.String(length=40), nullable=False),
        sa.Column("input_hash", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("response_payload", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "request_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "tito_provider_calls" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "tito_provider_calls" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "tito_provider_calls" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "tito_provider_calls"')
    op.drop_table("tito_provider_calls")

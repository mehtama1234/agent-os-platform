"""make trusted inference retries durable and idempotent"""

from alembic import op
import sqlalchemy as sa


revision = "a648c3ef109d"
down_revision = "f3a91c0d7e62"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tito_completion_requests",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("run_id", sa.String(), nullable=False),
        sa.Column("turn_index", sa.Integer(), nullable=False),
        sa.Column("request_hash", sa.String(length=64), nullable=False),
        sa.Column("upstream_request_id", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "run_id", "turn_index"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "tito_completion_requests" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "tito_completion_requests" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "tito_completion_requests" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "tito_completion_requests"')
    op.drop_table("tito_completion_requests")

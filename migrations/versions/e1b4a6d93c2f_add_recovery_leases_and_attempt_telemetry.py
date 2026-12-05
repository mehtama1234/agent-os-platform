"""coordinate outbox recovery and record attempt telemetry"""

from alembic import op
import sqlalchemy as sa


revision = "e1b4a6d93c2f"
down_revision = "8b63f0c8a21d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "vaultops_recovery_attempts",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("intent_id", sa.String(), nullable=False),
        sa.Column("worker_id", sa.String(), nullable=False),
        sa.Column("lease_expires_at", sa.Float(), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("lease_started_at", sa.String(), nullable=False),
        sa.Column("last_attempt_started_at", sa.String(), nullable=True),
        sa.Column("last_attempt_finished_at", sa.String(), nullable=True),
        sa.Column("last_outcome", sa.String(), nullable=True),
        sa.Column("last_error_class", sa.String(), nullable=True),
        sa.PrimaryKeyConstraint("tenant_id", "intent_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "vaultops_recovery_attempts" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "vaultops_recovery_attempts" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "vaultops_recovery_attempts" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "vaultops_recovery_attempts"')
    op.drop_table("vaultops_recovery_attempts")

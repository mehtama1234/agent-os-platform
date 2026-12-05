"""Bind study counters to their VaultOps study lifecycle."""

from alembic import op
import sqlalchemy as sa


revision = "54a8bc7d1e30"
down_revision = "e3109a84fd62"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Preserve historical tenant aggregates without attributing them to a study.
    op.rename_table("study_telemetry", "study_telemetry_legacy")
    op.create_table(
        "study_telemetry",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("study_key", sa.String(), nullable=False),
        sa.Column("event", sa.String(), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(
            ["tenant_id", "study_key"],
            ["run_journal.tenant", "run_journal.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("tenant_id", "study_key", "event"),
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
    op.rename_table("study_telemetry_legacy", "study_telemetry")

"""Bind study counters to their VaultOps study lifecycle."""

from alembic import op
from datetime import datetime, timezone
import sqlalchemy as sa


revision = "54a8bc7d1e30"
down_revision = "e3109a84fd62"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Preserve historical tenant aggregates without attributing them to a study.
    op.rename_table("study_telemetry", "study_telemetry_legacy")
    migrated_at = datetime.now(timezone.utc).isoformat()
    if op.get_bind().dialect.name == "postgresql":
        # A default backfills existing rows during DDL, even when FORCE RLS is on.
        op.add_column(
            "study_telemetry_legacy",
            sa.Column(
                "migrated_at",
                sa.String(),
                nullable=True,
                server_default=sa.text("'" + migrated_at + "'"),
            ),
        )
        op.alter_column(
            "study_telemetry_legacy", "migrated_at", server_default=None
        )
    else:
        op.add_column(
            "study_telemetry_legacy",
            sa.Column("migrated_at", sa.String(), nullable=True),
        )
        op.get_bind().execute(
            sa.text(
                'UPDATE "study_telemetry_legacy" SET migrated_at = :migrated_at '
                "WHERE migrated_at IS NULL"
            ),
            {"migrated_at": migrated_at},
        )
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
    op.drop_column("study_telemetry_legacy", "migrated_at")
    op.rename_table("study_telemetry_legacy", "study_telemetry")

"""Add immutable tenant-scoped withdrawal cleanup attempt evidence."""

from alembic import op
import sqlalchemy as sa


revision = "a7c3e91b5d20"
down_revision = "d9b4a1c9e203"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "purpose_withdrawal_cleanup_attempts",
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("attempt_id", sa.String(length=32), nullable=False),
        sa.Column("event_type", sa.String(length=16), nullable=False),
        sa.Column("target_type", sa.String(length=32), nullable=False),
        sa.Column("target_id", sa.String(length=256), nullable=False),
        sa.Column("schema_revision", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("started_at", sa.String(length=40), nullable=False),
        sa.Column("completed_at", sa.String(length=40), nullable=True),
        sa.Column("completed_components_json", sa.String(), nullable=False),
        sa.Column("failed_components_json", sa.String(), nullable=False),
        sa.Column("result_sha256", sa.String(length=64), nullable=False),
        sa.CheckConstraint(
            "target_type IN ('purpose_grant', 'source_family')",
            name="ck_withdrawal_cleanup_target_type",
        ),
        sa.CheckConstraint(
            "event_type IN ('started', 'finished')",
            name="ck_withdrawal_cleanup_event_type",
        ),
        sa.CheckConstraint(
            "status IN ('running', 'complete', 'review_required', 'failed')",
            name="ck_withdrawal_cleanup_status",
        ),
        sa.CheckConstraint("length(attempt_id) = 32", name="ck_withdrawal_cleanup_attempt_id_length"),
        sa.CheckConstraint("length(result_sha256) = 64", name="ck_withdrawal_cleanup_result_digest_length"),
        sa.CheckConstraint(
            "(event_type = 'started' AND status = 'running' AND completed_at IS NULL) OR "
            "(event_type = 'finished' AND status IN ('complete', 'review_required', 'failed') "
            "AND completed_at IS NOT NULL)",
            name="ck_withdrawal_cleanup_event_shape",
        ),
        sa.PrimaryKeyConstraint("tenant_id", "attempt_id", "event_type"),
    )
    op.create_index(
        "ix_withdrawal_cleanup_target",
        "purpose_withdrawal_cleanup_attempts",
        ["tenant_id", "target_type", "target_id", "started_at"],
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'ALTER TABLE "purpose_withdrawal_cleanup_attempts" ENABLE ROW LEVEL SECURITY'
        )
        op.execute(
            'ALTER TABLE "purpose_withdrawal_cleanup_attempts" FORCE ROW LEVEL SECURITY'
        )
        op.execute(
            'CREATE POLICY tenant_isolation ON "purpose_withdrawal_cleanup_attempts" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            'CREATE TRIGGER "purpose_withdrawal_cleanup_attempts_immutable" '
            'BEFORE UPDATE OR DELETE ON "purpose_withdrawal_cleanup_attempts" '
            "FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()"
        )
    else:
        op.execute(
            '''CREATE TRIGGER purpose_withdrawal_cleanup_attempts_immutable_update
            BEFORE UPDATE ON purpose_withdrawal_cleanup_attempts
            BEGIN SELECT RAISE(ABORT, 'withdrawal cleanup attempts are immutable'); END'''
        )
        op.execute(
            '''CREATE TRIGGER purpose_withdrawal_cleanup_attempts_immutable_delete
            BEFORE DELETE ON purpose_withdrawal_cleanup_attempts
            BEGIN SELECT RAISE(ABORT, 'withdrawal cleanup attempts are immutable'); END'''
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "purpose_withdrawal_cleanup_attempts_immutable" '
            'ON "purpose_withdrawal_cleanup_attempts"'
        )
        op.execute(
            'DROP POLICY IF EXISTS tenant_isolation '
            'ON "purpose_withdrawal_cleanup_attempts"'
        )
    else:
        op.execute("DROP TRIGGER IF EXISTS purpose_withdrawal_cleanup_attempts_immutable_update")
        op.execute("DROP TRIGGER IF EXISTS purpose_withdrawal_cleanup_attempts_immutable_delete")
    op.drop_index("ix_withdrawal_cleanup_target", table_name="purpose_withdrawal_cleanup_attempts")
    op.drop_table("purpose_withdrawal_cleanup_attempts")

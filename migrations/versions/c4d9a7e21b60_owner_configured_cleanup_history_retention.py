"""Add explicit owner-configured retention for cleanup history."""

from alembic import op
import sqlalchemy as sa


revision = "c4d9a7e21b60"
down_revision = "b8c5d7a2e641"
branch_labels = None
depends_on = None

_LEGACY_RETENTION_RULE = "Existing rows deliberately remain without a deadline"


def upgrade() -> None:
    # Legacy rows cannot be purged without a configured deadline.
    op.add_column("purpose_withdrawal_cleanup_attempts", sa.Column("retention_until", sa.String(40)))
    op.add_column("purpose_withdrawal_cleanup_attempts", sa.Column("target_scope_sha256", sa.String(64)))
    op.create_index(
        "ix_withdrawal_cleanup_retention", "purpose_withdrawal_cleanup_attempts",
        ["tenant_id", "retention_until"],
    )
    op.create_table(
        "purpose_withdrawal_cleanup_attempt_tombstones",
        sa.Column("tenant_id", sa.String(256), nullable=False),
        sa.Column("attempt_id", sa.String(32), nullable=False),
        sa.Column("target_type", sa.String(32), nullable=False),
        sa.Column("target_scope_sha256", sa.String(64), nullable=False),
        sa.Column("started_result_sha256", sa.String(64), nullable=False),
        sa.Column("finished_result_sha256", sa.String(64), nullable=False),
        sa.Column("purged_at", sa.String(40), nullable=False),
        sa.CheckConstraint("length(attempt_id) = 32", name="ck_cleanup_tombstone_attempt_id_length"),
        sa.CheckConstraint("length(target_scope_sha256) = 64", name="ck_cleanup_tombstone_scope_digest_length"),
        sa.CheckConstraint("length(started_result_sha256) = 64", name="ck_cleanup_tombstone_started_digest_length"),
        sa.CheckConstraint("length(finished_result_sha256) = 64", name="ck_cleanup_tombstone_finished_digest_length"),
        sa.PrimaryKeyConstraint("tenant_id", "attempt_id"),
    )
    op.create_index(
        "ix_withdrawal_cleanup_tombstone_scope",
        "purpose_withdrawal_cleanup_attempt_tombstones",
        ["tenant_id", "target_type", "target_scope_sha256", "attempt_id"],
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP TRIGGER IF EXISTS "purpose_withdrawal_cleanup_attempts_immutable" ON "purpose_withdrawal_cleanup_attempts"')
        for table in ("purpose_withdrawal_cleanup_attempt_tombstones",):
            op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
            op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
            op.execute(f'CREATE POLICY tenant_isolation ON "{table}" USING (tenant_id = current_setting(\'app.tenant_id\', true)) WITH CHECK (tenant_id = current_setting(\'app.tenant_id\', true))')
        op.execute('''CREATE FUNCTION guard_expired_withdrawal_cleanup_delete() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
            IF OLD.retention_until IS NULL OR OLD.target_scope_sha256 IS NULL OR
               OLD.retention_until::timestamptz > statement_timestamp() OR NOT EXISTS (
                 SELECT 1 FROM purpose_withdrawal_cleanup_attempts finished
                 WHERE finished.tenant_id=OLD.tenant_id AND finished.attempt_id=OLD.attempt_id
                   AND finished.event_type='finished' AND finished.status='complete'
                   AND finished.retention_until=OLD.retention_until
                   AND finished.target_scope_sha256=OLD.target_scope_sha256
               ) OR NOT EXISTS (
                 SELECT 1 FROM purpose_withdrawal_cleanup_attempt_tombstones tombstone
                 WHERE tombstone.tenant_id=OLD.tenant_id AND tombstone.attempt_id=OLD.attempt_id
                   AND tombstone.target_scope_sha256=OLD.target_scope_sha256
                   AND ((OLD.event_type='started' AND tombstone.started_result_sha256=OLD.result_sha256)
                     OR (OLD.event_type='finished' AND tombstone.finished_result_sha256=OLD.result_sha256))
               ) THEN RAISE EXCEPTION 'withdrawal cleanup event is not retention eligible'; END IF;
            RETURN OLD; END $$''')
        op.execute('CREATE TRIGGER "purpose_withdrawal_cleanup_attempts_immutable_update" BEFORE UPDATE ON "purpose_withdrawal_cleanup_attempts" FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()')
        op.execute('CREATE TRIGGER "purpose_withdrawal_cleanup_attempts_expiry_guard" BEFORE DELETE ON "purpose_withdrawal_cleanup_attempts" FOR EACH ROW EXECUTE FUNCTION guard_expired_withdrawal_cleanup_delete()')
        op.execute('CREATE TRIGGER "purpose_withdrawal_cleanup_attempt_tombstones_immutable" BEFORE UPDATE OR DELETE ON "purpose_withdrawal_cleanup_attempt_tombstones" FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()')
    else:
        op.execute('DROP TRIGGER IF EXISTS purpose_withdrawal_cleanup_attempts_immutable_delete')
        op.execute('''CREATE TRIGGER purpose_withdrawal_cleanup_attempts_expiry_guard BEFORE DELETE ON purpose_withdrawal_cleanup_attempts
            WHEN OLD.retention_until IS NULL OR OLD.target_scope_sha256 IS NULL OR julianday(OLD.retention_until)>julianday('now') OR NOT EXISTS (
              SELECT 1 FROM purpose_withdrawal_cleanup_attempts finished WHERE finished.tenant_id=OLD.tenant_id
                AND finished.attempt_id=OLD.attempt_id AND finished.event_type='finished' AND finished.status='complete'
                AND finished.retention_until=OLD.retention_until AND finished.target_scope_sha256=OLD.target_scope_sha256
            ) OR NOT EXISTS (SELECT 1 FROM purpose_withdrawal_cleanup_attempt_tombstones tombstone
              WHERE tombstone.tenant_id=OLD.tenant_id AND tombstone.attempt_id=OLD.attempt_id
                AND tombstone.target_scope_sha256=OLD.target_scope_sha256
                AND ((OLD.event_type='started' AND tombstone.started_result_sha256=OLD.result_sha256)
                  OR (OLD.event_type='finished' AND tombstone.finished_result_sha256=OLD.result_sha256)))
            BEGIN SELECT RAISE(ABORT, 'withdrawal cleanup event is not retention eligible'); END''')
        op.execute('''CREATE TRIGGER purpose_withdrawal_cleanup_attempt_tombstones_immutable_update BEFORE UPDATE ON purpose_withdrawal_cleanup_attempt_tombstones
            BEGIN SELECT RAISE(ABORT, 'withdrawal cleanup tombstones are immutable'); END''')
        op.execute('''CREATE TRIGGER purpose_withdrawal_cleanup_attempt_tombstones_immutable_delete BEFORE DELETE ON purpose_withdrawal_cleanup_attempt_tombstones
            BEGIN SELECT RAISE(ABORT, 'withdrawal cleanup tombstones are immutable'); END''')


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP TRIGGER IF EXISTS "purpose_withdrawal_cleanup_attempt_tombstones_immutable" ON "purpose_withdrawal_cleanup_attempt_tombstones"')
        op.execute('DROP TRIGGER IF EXISTS "purpose_withdrawal_cleanup_attempts_expiry_guard" ON "purpose_withdrawal_cleanup_attempts"')
        op.execute('DROP TRIGGER IF EXISTS "purpose_withdrawal_cleanup_attempts_immutable_update" ON "purpose_withdrawal_cleanup_attempts"')
        op.execute('DROP FUNCTION IF EXISTS guard_expired_withdrawal_cleanup_delete()')
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "purpose_withdrawal_cleanup_attempt_tombstones"')
    else:
        for trigger in (
            "purpose_withdrawal_cleanup_attempts_immutable_update",
            "purpose_withdrawal_cleanup_attempts_expiry_guard",
            "purpose_withdrawal_cleanup_attempt_tombstones_immutable_update",
            "purpose_withdrawal_cleanup_attempt_tombstones_immutable_delete",
        ):
            op.execute(f'DROP TRIGGER IF EXISTS "{trigger}"')
    op.drop_index(
        "ix_withdrawal_cleanup_tombstone_scope",
        table_name="purpose_withdrawal_cleanup_attempt_tombstones",
    )
    op.drop_table("purpose_withdrawal_cleanup_attempt_tombstones")
    op.drop_index("ix_withdrawal_cleanup_retention", table_name="purpose_withdrawal_cleanup_attempts")
    op.drop_column("purpose_withdrawal_cleanup_attempts", "target_scope_sha256")
    op.drop_column("purpose_withdrawal_cleanup_attempts", "retention_until")
    if op.get_bind().dialect.name == "postgresql":
        op.execute('CREATE TRIGGER "purpose_withdrawal_cleanup_attempts_immutable" BEFORE UPDATE OR DELETE ON "purpose_withdrawal_cleanup_attempts" FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()')
    else:
        op.execute('''CREATE TRIGGER purpose_withdrawal_cleanup_attempts_immutable_update BEFORE UPDATE ON purpose_withdrawal_cleanup_attempts
            BEGIN SELECT RAISE(ABORT, 'withdrawal cleanup attempts are immutable'); END''')
        op.execute('''CREATE TRIGGER purpose_withdrawal_cleanup_attempts_immutable_delete BEFORE DELETE ON purpose_withdrawal_cleanup_attempts
            BEGIN SELECT RAISE(ABORT, 'withdrawal cleanup attempts are immutable'); END''')

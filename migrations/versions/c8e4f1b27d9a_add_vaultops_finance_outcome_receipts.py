"""Add separate, immutable VaultOps finance outcome receipts."""

from alembic import op
import sqlalchemy as sa


revision = "c8e4f1b27d9a"
down_revision = "f7c1a9d3e520"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "vaultops_finance_outcome_receipts",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("study_id", sa.String(length=32), nullable=False),
        sa.Column("case_id", sa.String(length=64), nullable=False),
        sa.Column("study_key", sa.String(), nullable=False),
        sa.Column("receipt_sha256", sa.String(length=64), nullable=False),
        sa.Column("receipt_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "study_key"],
            ["run_journal.tenant", "run_journal.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("tenant_id", "study_id", "case_id"),
    )
    op.create_table(
        "vaultops_finance_outcome_tombstones",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("study_id", sa.String(length=32), nullable=False),
        sa.Column("case_id", sa.String(length=64), nullable=False),
        sa.Column("receipt_sha256", sa.String(length=64), nullable=False),
        sa.Column("source_family_id", sa.String(length=256), nullable=False),
        sa.Column("receipt_version", sa.String(length=128), nullable=False),
        sa.Column("purge_reason", sa.String(length=32), nullable=False),
        sa.Column("purged_at", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "study_id", "case_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        for table in (
            "vaultops_finance_outcome_receipts",
            "vaultops_finance_outcome_tombstones",
        ):
            op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
            op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
            op.execute(
                f'''CREATE POLICY tenant_isolation ON "{table}"
                USING (tenant_id = current_setting('app.tenant_id', true))
                WITH CHECK (tenant_id = current_setting('app.tenant_id', true))'''
            )
        op.execute(
            '''CREATE TRIGGER "vaultops_finance_outcome_receipts_immutable"
            BEFORE UPDATE ON "vaultops_finance_outcome_receipts"
            FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()'''
        )
        op.execute(
            '''CREATE FUNCTION protect_vaultops_finance_outcome_tombstone() RETURNS trigger AS $$
            BEGIN RAISE EXCEPTION 'VaultOps finance outcome tombstones are immutable'; END;
            $$ LANGUAGE plpgsql'''
        )
        for action in ("UPDATE", "DELETE"):
            op.execute(
                f'''CREATE TRIGGER "vaultops_finance_outcome_tombstones_immutable_{action.lower()}"
                BEFORE {action} ON "vaultops_finance_outcome_tombstones"
                FOR EACH ROW EXECUTE FUNCTION protect_vaultops_finance_outcome_tombstone()'''
            )
        op.execute(
            '''CREATE FUNCTION tombstone_vaultops_finance_outcome_receipt() RETURNS trigger AS $$
            BEGIN
                INSERT INTO vaultops_finance_outcome_tombstones
                    (tenant_id, study_id, case_id, receipt_sha256, source_family_id,
                     receipt_version, purge_reason, purged_at)
                VALUES (
                    OLD.tenant_id, OLD.study_id, OLD.case_id, OLD.receipt_sha256,
                    COALESCE(OLD.receipt_json ->> 'source_family_id', ''),
                    COALESCE(OLD.receipt_json ->> 'receipt_version', ''),
                    'study_deleted', clock_timestamp()::text
                ) ON CONFLICT (tenant_id, study_id, case_id) DO NOTHING;
                RETURN OLD;
            END;
            $$ LANGUAGE plpgsql'''
        )
        op.execute(
            '''CREATE TRIGGER "vaultops_finance_outcome_receipts_tombstone_before_delete"
            BEFORE DELETE ON "vaultops_finance_outcome_receipts" FOR EACH ROW
            EXECUTE FUNCTION tombstone_vaultops_finance_outcome_receipt()'''
        )
    else:
        for action in ("update", "delete"):
            op.execute(
                f'''CREATE TRIGGER "vaultops_finance_outcome_tombstones_immutable_{action}"
                BEFORE {action.upper()} ON "vaultops_finance_outcome_tombstones"
                BEGIN SELECT RAISE(ABORT, 'VaultOps finance outcome tombstones are immutable'); END'''
            )
        op.execute(
            '''CREATE TRIGGER "vaultops_finance_outcome_receipts_immutable_update"
            BEFORE UPDATE ON "vaultops_finance_outcome_receipts"
            BEGIN SELECT RAISE(ABORT, 'VaultOps finance outcome receipts are immutable'); END'''
        )
        op.execute(
            '''CREATE TRIGGER "vaultops_finance_outcome_receipts_tombstone_after_delete"
            AFTER DELETE ON "vaultops_finance_outcome_receipts"
            BEGIN
                INSERT OR IGNORE INTO vaultops_finance_outcome_tombstones
                    (tenant_id, study_id, case_id, receipt_sha256, source_family_id,
                     receipt_version, purge_reason, purged_at)
                VALUES (
                    OLD.tenant_id, OLD.study_id, OLD.case_id, OLD.receipt_sha256,
                    COALESCE(json_extract(OLD.receipt_json, '$.source_family_id'), ''),
                    COALESCE(json_extract(OLD.receipt_json, '$.receipt_version'), ''),
                    'study_deleted', strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now')
                );
            END'''
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "vaultops_finance_outcome_receipts_tombstone_before_delete" '
            'ON "vaultops_finance_outcome_receipts"'
        )
        op.execute(
            'DROP TRIGGER IF EXISTS "vaultops_finance_outcome_receipts_immutable" '
            'ON "vaultops_finance_outcome_receipts"'
        )
        for action in ("update", "delete"):
            op.execute(
                f'DROP TRIGGER IF EXISTS "vaultops_finance_outcome_tombstones_immutable_{action}" '
                'ON "vaultops_finance_outcome_tombstones"'
            )
        for table in (
            "vaultops_finance_outcome_receipts",
            "vaultops_finance_outcome_tombstones",
        ):
            op.execute(f'DROP POLICY IF EXISTS tenant_isolation ON "{table}"')
        op.execute("DROP FUNCTION IF EXISTS tombstone_vaultops_finance_outcome_receipt()")
        op.execute("DROP FUNCTION IF EXISTS protect_vaultops_finance_outcome_tombstone()")
    else:
        for trigger in (
            "vaultops_finance_outcome_receipts_tombstone_after_delete",
            "vaultops_finance_outcome_receipts_immutable_update",
            "vaultops_finance_outcome_tombstones_immutable_update",
            "vaultops_finance_outcome_tombstones_immutable_delete",
        ):
            op.execute(f'DROP TRIGGER IF EXISTS "{trigger}"')
    op.drop_table("vaultops_finance_outcome_tombstones")
    op.drop_table("vaultops_finance_outcome_receipts")

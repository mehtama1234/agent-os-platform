"""Preserve minimal VaultOps receipt lineage when study evidence is purged."""

from alembic import op
import sqlalchemy as sa


revision = "da72b6f0c319"
down_revision = "c42e7d91a5f0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "vaultops_adjudication_tombstones",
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
        op.execute('ALTER TABLE "vaultops_adjudication_tombstones" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "vaultops_adjudication_tombstones" FORCE ROW LEVEL SECURITY')
        op.execute(
            '''CREATE POLICY tenant_isolation ON "vaultops_adjudication_tombstones"
            USING (tenant_id = current_setting('app.tenant_id', true))
            WITH CHECK (tenant_id = current_setting('app.tenant_id', true))'''
        )
        op.execute(
            '''CREATE FUNCTION protect_vaultops_adjudication_tombstone() RETURNS trigger AS $$
            BEGIN RAISE EXCEPTION 'VaultOps adjudication tombstones are immutable'; END;
            $$ LANGUAGE plpgsql'''
        )
        for action in ("UPDATE", "DELETE"):
            op.execute(
                f'''CREATE TRIGGER "vaultops_adjudication_tombstones_immutable_{action.lower()}"
                BEFORE {action} ON "vaultops_adjudication_tombstones" FOR EACH ROW
                EXECUTE FUNCTION protect_vaultops_adjudication_tombstone()'''
            )
        op.execute(
            '''CREATE FUNCTION tombstone_vaultops_adjudication_receipt() RETURNS trigger AS $$
            BEGIN
                INSERT INTO vaultops_adjudication_tombstones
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
            '''CREATE TRIGGER "vaultops_adjudication_receipts_tombstone_before_delete"
            BEFORE DELETE ON "vaultops_adjudication_receipts" FOR EACH ROW
            EXECUTE FUNCTION tombstone_vaultops_adjudication_receipt()'''
        )
    else:
        for action in ("update", "delete"):
            op.execute(
                f'''CREATE TRIGGER "vaultops_adjudication_tombstones_immutable_{action}"
                BEFORE {action.upper()} ON "vaultops_adjudication_tombstones"
                BEGIN SELECT RAISE(ABORT, 'VaultOps adjudication tombstones are immutable'); END'''
            )
        op.execute(
            '''CREATE TRIGGER "vaultops_adjudication_receipts_tombstone_after_delete"
            AFTER DELETE ON "vaultops_adjudication_receipts"
            BEGIN
                INSERT OR IGNORE INTO vaultops_adjudication_tombstones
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
            'DROP TRIGGER IF EXISTS "vaultops_adjudication_receipts_tombstone_before_delete" '
            'ON "vaultops_adjudication_receipts"'
        )
        for action in ("update", "delete"):
            op.execute(
                f'DROP TRIGGER IF EXISTS "vaultops_adjudication_tombstones_immutable_{action}" '
                'ON "vaultops_adjudication_tombstones"'
            )
        op.execute(
            'DROP POLICY IF EXISTS tenant_isolation ON "vaultops_adjudication_tombstones"'
        )
        op.execute("DROP FUNCTION IF EXISTS tombstone_vaultops_adjudication_receipt()")
        op.execute("DROP FUNCTION IF EXISTS protect_vaultops_adjudication_tombstone()")
    else:
        op.execute(
            'DROP TRIGGER IF EXISTS "vaultops_adjudication_receipts_tombstone_after_delete"'
        )
        for action in ("update", "delete"):
            op.execute(
                f'DROP TRIGGER IF EXISTS "vaultops_adjudication_tombstones_immutable_{action}"'
            )
    op.drop_table("vaultops_adjudication_tombstones")

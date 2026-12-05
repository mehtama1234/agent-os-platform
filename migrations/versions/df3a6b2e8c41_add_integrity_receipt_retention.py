"""Add expiry and minimal purge evidence for trajectory integrity receipts."""

from alembic import op
import sqlalchemy as sa


revision = "df3a6b2e8c41"
down_revision = "c7e1a0b3f942"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "trajectory_integrity_receipts",
        sa.Column("retention_until", sa.String(length=40), nullable=True),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "trajectory_integrity_receipts_immutable" '
            'ON "trajectory_integrity_receipts"'
        )
    else:
        op.execute(
            'DROP TRIGGER IF EXISTS "trajectory_integrity_receipts_immutable_update"'
        )
        op.execute(
            'DROP TRIGGER IF EXISTS "trajectory_integrity_receipts_immutable_delete"'
        )
    op.create_index(
        "ix_trajectory_integrity_receipts_retention",
        "trajectory_integrity_receipts",
        ["tenant_id", "retention_until"],
    )
    if op.get_bind().dialect.name == "postgresql":
        # The migration role owns these tables. Temporarily remove FORCE so it
        # can backfill all tenants in this locked schema migration; restore it
        # before the migration transaction completes.
        op.execute('ALTER TABLE "trajectory_manifests" NO FORCE ROW LEVEL SECURITY')
        op.execute(
            'ALTER TABLE "trajectory_integrity_receipts" NO FORCE ROW LEVEL SECURITY'
        )
        op.execute(
            "UPDATE trajectory_integrity_receipts AS receipt "
            "SET retention_until = manifest.manifest_json ->> 'retention_until' "
            "FROM trajectory_manifests AS manifest "
            "WHERE receipt.tenant_id = manifest.tenant_id "
            "AND receipt.trajectory_id = manifest.trajectory_id "
            "AND receipt.retention_until IS NULL "
            "AND manifest.manifest_json ->> 'retention_until' IS NOT NULL"
        )
        op.execute('ALTER TABLE "trajectory_manifests" FORCE ROW LEVEL SECURITY')
        op.execute(
            'ALTER TABLE "trajectory_integrity_receipts" FORCE ROW LEVEL SECURITY'
        )
    else:
        op.execute(
            "UPDATE trajectory_integrity_receipts "
            "SET retention_until = (SELECT json_extract(manifest_json, '$.retention_until') "
            "FROM trajectory_manifests WHERE trajectory_manifests.tenant_id = "
            "trajectory_integrity_receipts.tenant_id AND trajectory_manifests.trajectory_id = "
            "trajectory_integrity_receipts.trajectory_id) "
            "WHERE retention_until IS NULL AND EXISTS (SELECT 1 FROM trajectory_manifests "
            "WHERE trajectory_manifests.tenant_id = trajectory_integrity_receipts.tenant_id "
            "AND trajectory_manifests.trajectory_id = trajectory_integrity_receipts.trajectory_id "
            "AND json_extract(manifest_json, '$.retention_until') IS NOT NULL)"
        )
    op.create_table(
        "trajectory_integrity_receipt_tombstones",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("receipt_id", sa.String(length=32), nullable=False),
        sa.Column("receipt_sha256", sa.String(length=64), nullable=False),
        sa.Column("purged_at", sa.String(length=40), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "receipt_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'ALTER TABLE "trajectory_integrity_receipt_tombstones" '
            "ENABLE ROW LEVEL SECURITY"
        )
        op.execute(
            'ALTER TABLE "trajectory_integrity_receipt_tombstones" '
            "FORCE ROW LEVEL SECURITY"
        )
        op.execute(
            'CREATE POLICY tenant_isolation ON "trajectory_integrity_receipt_tombstones" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            '''CREATE TRIGGER "trajectory_integrity_receipt_tombstones_immutable_update"
            BEFORE UPDATE ON "trajectory_integrity_receipt_tombstones"
            FOR EACH ROW EXECUTE FUNCTION protect_trajectory_integrity_receipt()'''
        )
        op.execute(
            '''CREATE TRIGGER "trajectory_integrity_receipt_tombstones_immutable_delete"
            BEFORE DELETE ON "trajectory_integrity_receipt_tombstones"
            FOR EACH ROW EXECUTE FUNCTION protect_trajectory_integrity_receipt()'''
        )
        op.execute(
            '''CREATE OR REPLACE FUNCTION protect_trajectory_integrity_receipt() RETURNS trigger AS $$
            BEGIN
                IF TG_TABLE_NAME = 'trajectory_integrity_receipt_tombstones' THEN
                    RAISE EXCEPTION 'trajectory integrity receipt tombstones are immutable';
                END IF;
                IF TG_OP = 'DELETE' THEN
                    IF OLD.retention_until IS NULL
                       OR OLD.retention_until::timestamptz > statement_timestamp() THEN
                        RAISE EXCEPTION 'trajectory integrity receipts are immutable before retention expiry';
                    END IF;
                    INSERT INTO trajectory_integrity_receipt_tombstones
                        (tenant_id, receipt_id, receipt_sha256, purged_at)
                    VALUES (OLD.tenant_id, OLD.receipt_id, OLD.receipt_sha256,
                        clock_timestamp()::text)
                    ON CONFLICT (tenant_id, receipt_id) DO NOTHING;
                    RETURN OLD;
                END IF;
                RAISE EXCEPTION 'trajectory integrity receipts are immutable';
            END;
            $$ LANGUAGE plpgsql'''
        )
        op.execute(
            'CREATE TRIGGER "trajectory_integrity_receipts_immutable" '
            'BEFORE UPDATE OR DELETE ON "trajectory_integrity_receipts" '
            'FOR EACH ROW EXECUTE FUNCTION protect_trajectory_integrity_receipt()'
        )
    else:
        op.execute(
            '''CREATE TRIGGER "trajectory_integrity_receipts_immutable_update"
            BEFORE UPDATE ON "trajectory_integrity_receipts"
            BEGIN SELECT RAISE(ABORT, 'trajectory integrity receipts are immutable'); END'''
        )
        op.execute(
            '''CREATE TRIGGER "trajectory_integrity_receipts_immutable_delete"
            BEFORE DELETE ON "trajectory_integrity_receipts"
            WHEN OLD.retention_until IS NULL OR
                 julianday(OLD.retention_until) IS NULL OR
                 julianday(OLD.retention_until) > julianday('now')
            BEGIN SELECT RAISE(ABORT, 'trajectory integrity receipt is not retention-eligible'); END'''
        )
        op.execute(
            '''CREATE TRIGGER "trajectory_integrity_receipts_tombstone_after_delete"
            AFTER DELETE ON "trajectory_integrity_receipts"
            BEGIN
                INSERT OR IGNORE INTO trajectory_integrity_receipt_tombstones
                    (tenant_id, receipt_id, receipt_sha256, purged_at)
                VALUES (OLD.tenant_id, OLD.receipt_id, OLD.receipt_sha256,
                    strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now'));
            END'''
        )
        op.execute(
            '''CREATE TRIGGER "trajectory_integrity_receipt_tombstones_immutable_update"
            BEFORE UPDATE ON "trajectory_integrity_receipt_tombstones"
            BEGIN SELECT RAISE(ABORT, 'trajectory integrity receipt tombstones are immutable'); END'''
        )
        op.execute(
            '''CREATE TRIGGER "trajectory_integrity_receipt_tombstones_immutable_delete"
            BEFORE DELETE ON "trajectory_integrity_receipt_tombstones"
            BEGIN SELECT RAISE(ABORT, 'trajectory integrity receipt tombstones are immutable'); END'''
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "trajectory_integrity_receipt_tombstones_immutable_update" '
            'ON "trajectory_integrity_receipt_tombstones"'
        )
        op.execute(
            'DROP TRIGGER IF EXISTS "trajectory_integrity_receipt_tombstones_immutable_delete" '
            'ON "trajectory_integrity_receipt_tombstones"'
        )
        op.execute(
            'DROP POLICY IF EXISTS tenant_isolation ON "trajectory_integrity_receipt_tombstones"'
        )
        op.execute(
            '''CREATE OR REPLACE FUNCTION protect_trajectory_integrity_receipt() RETURNS trigger AS $$
            BEGIN RAISE EXCEPTION 'trajectory integrity receipts are immutable'; END;
            $$ LANGUAGE plpgsql'''
        )
    else:
        op.execute(
            'DROP TRIGGER IF EXISTS "trajectory_integrity_receipts_tombstone_after_delete"'
        )
        op.execute(
            'DROP TRIGGER IF EXISTS "trajectory_integrity_receipt_tombstones_immutable_update"'
        )
        op.execute(
            'DROP TRIGGER IF EXISTS "trajectory_integrity_receipt_tombstones_immutable_delete"'
        )
        op.execute(
            'DROP TRIGGER IF EXISTS "trajectory_integrity_receipts_immutable_delete"'
        )
        op.execute(
            '''CREATE TRIGGER "trajectory_integrity_receipts_immutable_delete"
            BEFORE DELETE ON "trajectory_integrity_receipts"
            BEGIN SELECT RAISE(ABORT, 'trajectory integrity receipts are immutable'); END'''
        )
    op.drop_table("trajectory_integrity_receipt_tombstones")
    op.drop_index(
        "ix_trajectory_integrity_receipts_retention",
        table_name="trajectory_integrity_receipts",
    )
    op.drop_column("trajectory_integrity_receipts", "retention_until")

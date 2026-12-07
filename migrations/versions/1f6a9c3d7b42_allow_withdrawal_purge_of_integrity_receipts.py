"""Allow source-family withdrawal to purge linked integrity receipts."""

from alembic import op


revision = "1f6a9c3d7b42"
down_revision = "f39c1be602ad"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            '''CREATE OR REPLACE FUNCTION protect_trajectory_integrity_receipt() RETURNS trigger AS $$
            BEGIN
                IF TG_TABLE_NAME = 'trajectory_integrity_receipt_tombstones' THEN
                    RAISE EXCEPTION 'trajectory integrity receipt tombstones are immutable';
                END IF;
                IF TG_OP = 'DELETE' THEN
                    IF (OLD.retention_until IS NULL
                        OR OLD.retention_until::timestamptz > statement_timestamp())
                       AND NOT EXISTS (
                           SELECT 1 FROM source_family_withdrawals AS withdrawal
                           WHERE withdrawal.tenant_id = OLD.tenant_id
                             AND withdrawal.source_family_id = OLD.receipt_json ->> 'source_family_id'
                       ) THEN
                        RAISE EXCEPTION 'trajectory integrity receipts are immutable before expiry or family withdrawal';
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
    else:
        op.execute('DROP TRIGGER IF EXISTS "trajectory_integrity_receipts_immutable_delete"')
        op.execute(
            '''CREATE TRIGGER "trajectory_integrity_receipts_immutable_delete"
            BEFORE DELETE ON "trajectory_integrity_receipts"
            WHEN (OLD.retention_until IS NULL OR
                  julianday(OLD.retention_until) IS NULL OR
                  julianday(OLD.retention_until) > julianday('now'))
             AND NOT EXISTS (
                SELECT 1 FROM source_family_withdrawals AS withdrawal
                WHERE withdrawal.tenant_id = OLD.tenant_id
                  AND withdrawal.source_family_id = json_extract(OLD.receipt_json, '$.source_family_id')
             )
            BEGIN SELECT RAISE(ABORT, 'trajectory integrity receipt is not retention-eligible or family-withdrawn'); END'''
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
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
    else:
        op.execute('DROP TRIGGER IF EXISTS "trajectory_integrity_receipts_immutable_delete"')
        op.execute(
            '''CREATE TRIGGER "trajectory_integrity_receipts_immutable_delete"
            BEFORE DELETE ON "trajectory_integrity_receipts"
            WHEN OLD.retention_until IS NULL OR
                 julianday(OLD.retention_until) IS NULL OR
                 julianday(OLD.retention_until) > julianday('now')
            BEGIN SELECT RAISE(ABORT, 'trajectory integrity receipt is not retention-eligible'); END'''
        )

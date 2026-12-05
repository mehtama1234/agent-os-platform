"""Bind new Closed-Loop cycles to their declared source family."""

from alembic import op
import sqlalchemy as sa


revision = "1d7c5a9e4b31"
down_revision = "c91e8a4b2d73"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "closed_loop_cycles",
        sa.Column("source_family_id", sa.String(length=256), nullable=True),
    )
    op.create_index(
        "ix_closed_loop_cycles_tenant_source_family",
        "closed_loop_cycles",
        ["tenant_id", "source_family_id"],
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            '''CREATE OR REPLACE FUNCTION guard_product_artifact_delete() RETURNS trigger AS $$
            DECLARE artifact_key text;
                    family_withdrawn boolean := false;
            BEGIN
                IF TG_TABLE_NAME = 'closed_loop_cycles' THEN
                    artifact_key := OLD.cycle_id;
                    family_withdrawn := OLD.source_family_id IS NOT NULL AND EXISTS (
                        SELECT 1 FROM source_family_withdrawals w
                        WHERE w.tenant_id = OLD.tenant_id
                          AND w.source_family_id = OLD.source_family_id
                    );
                ELSE
                    artifact_key := OLD.patch_id;
                END IF;
                IF NOT family_withdrawn AND (
                    OLD.retention_until IS NULL OR
                    OLD.retention_until::timestamptz > statement_timestamp()
                ) THEN
                    RAISE EXCEPTION 'product artifact is not retention-eligible';
                END IF;
                IF NOT EXISTS (
                    SELECT 1 FROM product_artifact_tombstones t
                    WHERE t.tenant_id = OLD.tenant_id AND
                      t.artifact_kind = TG_TABLE_NAME AND t.artifact_id = artifact_key
                ) THEN
                    RAISE EXCEPTION 'product artifact tombstone is required';
                END IF;
                RETURN OLD;
            END;
            $$ LANGUAGE plpgsql'''
        )
    else:
        op.execute('DROP TRIGGER IF EXISTS "closed_loop_cycles_retention_delete"')
        op.execute(
            '''CREATE TRIGGER "closed_loop_cycles_retention_delete" BEFORE DELETE ON "closed_loop_cycles"
            WHEN (
              (OLD.source_family_id IS NULL OR NOT EXISTS (
                SELECT 1 FROM source_family_withdrawals w
                WHERE w.tenant_id = OLD.tenant_id
                  AND w.source_family_id = OLD.source_family_id
              )) AND (
                OLD.retention_until IS NULL OR julianday(OLD.retention_until) IS NULL OR
                julianday(OLD.retention_until) > julianday('now')
              )
            ) OR NOT EXISTS (
              SELECT 1 FROM product_artifact_tombstones t WHERE
              t.tenant_id = OLD.tenant_id AND t.artifact_kind = 'closed_loop_cycles' AND
              t.artifact_id = OLD.cycle_id
            )
            BEGIN SELECT RAISE(ABORT, 'product artifact requires expiry or withdrawal and tombstone'); END'''
        )


def downgrade() -> None:
    op.drop_index(
        "ix_closed_loop_cycles_tenant_source_family",
        table_name="closed_loop_cycles",
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            '''CREATE OR REPLACE FUNCTION guard_product_artifact_delete() RETURNS trigger AS $$
            DECLARE artifact_key text;
            BEGIN
                IF OLD.retention_until IS NULL OR
                   OLD.retention_until::timestamptz > statement_timestamp() THEN
                    RAISE EXCEPTION 'product artifact is not retention-eligible';
                END IF;
                IF TG_TABLE_NAME = 'closed_loop_cycles' THEN
                    artifact_key := OLD.cycle_id;
                ELSE
                    artifact_key := OLD.patch_id;
                END IF;
                IF NOT EXISTS (
                    SELECT 1 FROM product_artifact_tombstones t
                    WHERE t.tenant_id = OLD.tenant_id AND
                      t.artifact_kind = TG_TABLE_NAME AND t.artifact_id = artifact_key
                ) THEN
                    RAISE EXCEPTION 'product artifact tombstone is required';
                END IF;
                RETURN OLD;
            END;
            $$ LANGUAGE plpgsql'''
        )
    else:
        op.execute('DROP TRIGGER IF EXISTS "closed_loop_cycles_retention_delete"')
        op.execute(
            '''CREATE TRIGGER "closed_loop_cycles_retention_delete" BEFORE DELETE ON "closed_loop_cycles"
            WHEN OLD.retention_until IS NULL OR julianday(OLD.retention_until) IS NULL OR
              julianday(OLD.retention_until) > julianday('now') OR NOT EXISTS (
                SELECT 1 FROM product_artifact_tombstones t WHERE
                t.tenant_id = OLD.tenant_id AND t.artifact_kind = 'closed_loop_cycles' AND
                t.artifact_id = OLD.cycle_id)
            BEGIN SELECT RAISE(ABORT, 'product artifact requires expiry and tombstone'); END'''
        )
    op.drop_column("closed_loop_cycles", "source_family_id")

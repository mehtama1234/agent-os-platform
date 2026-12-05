"""Add tenant retention and deletion tombstones to product artifacts."""

from alembic import op
import sqlalchemy as sa


revision = "86cbf14a23d9"
down_revision = "74a1f0b9d2ce"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table in ("closed_loop_cycles", "fast_loop_patches"):
        op.add_column(table, sa.Column("retention_until", sa.String(length=40), nullable=True))
        op.create_index(f"ix_{table}_retention", table, ["tenant_id", "retention_until"])
    op.create_table(
        "product_artifact_tombstones",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("artifact_kind", sa.String(length=32), nullable=False),
        sa.Column("artifact_id", sa.String(), nullable=False),
        sa.Column("payload_sha256", sa.String(length=64), nullable=False),
        sa.Column("purged_at", sa.String(length=40), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "artifact_kind", "artifact_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "product_artifact_tombstones" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "product_artifact_tombstones" FORCE ROW LEVEL SECURITY')
        op.execute(
            '''CREATE POLICY tenant_isolation ON "product_artifact_tombstones"
            USING (tenant_id = current_setting('app.tenant_id', true))
            WITH CHECK (tenant_id = current_setting('app.tenant_id', true))'''
        )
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
        for table in ("closed_loop_cycles", "fast_loop_patches"):
            op.execute(
                f'''CREATE TRIGGER "{table}_retention_delete"
                BEFORE DELETE ON "{table}" FOR EACH ROW
                EXECUTE FUNCTION guard_product_artifact_delete()'''
            )
        op.execute(
            '''CREATE OR REPLACE FUNCTION guard_product_artifact_tombstone_mutation() RETURNS trigger AS $$
            BEGIN RAISE EXCEPTION 'product artifact tombstones are immutable'; END;
            $$ LANGUAGE plpgsql'''
        )
        for action in ("UPDATE", "DELETE"):
            op.execute(
                f'''CREATE TRIGGER "product_artifact_tombstones_immutable_{action.lower()}"
                BEFORE {action} ON "product_artifact_tombstones" FOR EACH ROW
                EXECUTE FUNCTION guard_product_artifact_tombstone_mutation()'''
            )
    else:
        for table, key in (("closed_loop_cycles", "cycle_id"), ("fast_loop_patches", "patch_id")):
            op.execute(
                f'''CREATE TRIGGER "{table}_retention_delete" BEFORE DELETE ON "{table}"
                WHEN OLD.retention_until IS NULL OR julianday(OLD.retention_until) IS NULL OR
                  julianday(OLD.retention_until) > julianday('now') OR NOT EXISTS (
                    SELECT 1 FROM product_artifact_tombstones t WHERE
                    t.tenant_id = OLD.tenant_id AND t.artifact_kind = '{table}' AND
                    t.artifact_id = OLD.{key})
                BEGIN SELECT RAISE(ABORT, 'product artifact requires expiry and tombstone'); END'''
            )
        for action in ("update", "delete"):
            op.execute(
                f'''CREATE TRIGGER "product_artifact_tombstones_immutable_{action}"
                BEFORE {action.upper()} ON "product_artifact_tombstones"
                BEGIN SELECT RAISE(ABORT, 'product artifact tombstones are immutable'); END'''
            )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        for table in ("closed_loop_cycles", "fast_loop_patches"):
            op.execute(f'DROP TRIGGER IF EXISTS "{table}_retention_delete" ON "{table}"')
        for action in ("update", "delete"):
            op.execute(
                f'DROP TRIGGER IF EXISTS "product_artifact_tombstones_immutable_{action}" '
                'ON "product_artifact_tombstones"'
            )
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "product_artifact_tombstones"')
        op.execute("DROP FUNCTION IF EXISTS guard_product_artifact_delete()")
        op.execute("DROP FUNCTION IF EXISTS guard_product_artifact_tombstone_mutation()")
    else:
        for table in ("closed_loop_cycles", "fast_loop_patches"):
            op.execute(f'DROP TRIGGER IF EXISTS "{table}_retention_delete"')
        for action in ("update", "delete"):
            op.execute(f'DROP TRIGGER IF EXISTS "product_artifact_tombstones_immutable_{action}"')
    op.drop_table("product_artifact_tombstones")
    for table in ("fast_loop_patches", "closed_loop_cycles"):
        op.drop_index(f"ix_{table}_retention", table_name=table)
        op.drop_column(table, "retention_until")

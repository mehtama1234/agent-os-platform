"""Prevent reuse of Closed-Loop and Fast-Loop artifact IDs after purge."""

from alembic import op


revision = "e3109a84fd62"
down_revision = "da72b6f0c319"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            '''CREATE FUNCTION guard_product_artifact_id_reuse() RETURNS trigger AS $$
            DECLARE artifact_key text;
            BEGIN
                IF TG_TABLE_NAME = 'closed_loop_cycles' THEN
                    artifact_key := NEW.cycle_id;
                ELSE
                    artifact_key := NEW.patch_id;
                END IF;
                IF EXISTS (
                    SELECT 1 FROM product_artifact_tombstones t
                    WHERE t.tenant_id = NEW.tenant_id
                      AND t.artifact_kind = TG_TABLE_NAME
                      AND t.artifact_id = artifact_key
                ) THEN
                    RAISE EXCEPTION 'product artifact ID is tombstoned and cannot be reused';
                END IF;
                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql'''
        )
        for table in ("closed_loop_cycles", "fast_loop_patches"):
            op.execute(
                f'''CREATE TRIGGER "{table}_tombstone_id_reuse"
                BEFORE INSERT ON "{table}" FOR EACH ROW
                EXECUTE FUNCTION guard_product_artifact_id_reuse()'''
            )
    else:
        for table, id_column in (
            ("closed_loop_cycles", "cycle_id"),
            ("fast_loop_patches", "patch_id"),
        ):
            op.execute(
                f'''CREATE TRIGGER IF NOT EXISTS "{table}_tombstone_id_reuse"
                BEFORE INSERT ON "{table}"
                WHEN EXISTS (
                    SELECT 1 FROM product_artifact_tombstones t
                    WHERE t.tenant_id = NEW.tenant_id
                      AND t.artifact_kind = '{table}'
                      AND t.artifact_id = NEW.{id_column}
                )
                BEGIN SELECT RAISE(ABORT, 'product artifact ID is tombstoned and cannot be reused'); END'''
            )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        for table in ("closed_loop_cycles", "fast_loop_patches"):
            op.execute(f'DROP TRIGGER IF EXISTS "{table}_tombstone_id_reuse" ON "{table}"')
        op.execute("DROP FUNCTION IF EXISTS guard_product_artifact_id_reuse()")
    else:
        for table in ("closed_loop_cycles", "fast_loop_patches"):
            op.execute(f'DROP TRIGGER IF EXISTS "{table}_tombstone_id_reuse"')

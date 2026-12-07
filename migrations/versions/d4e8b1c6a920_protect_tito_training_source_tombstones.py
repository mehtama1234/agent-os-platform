"""make PostgreSQL TITO training-source tombstones append-only"""

from alembic import op


revision = "d4e8b1c6a920"
down_revision = "b17f8c2d4a90"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            """CREATE FUNCTION require_tito_training_source_tombstone()
            RETURNS trigger AS $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM tito_training_source_tombstones
                    WHERE tenant_id = OLD.tenant_id
                      AND manifest_id = OLD.manifest_id
                      AND authorization_sha256 = OLD.authorization_sha256
                ) THEN
                    RAISE EXCEPTION
                        'TITO training source manifest deletion requires a tombstone';
                END IF;
                RETURN OLD;
            END;
            $$ LANGUAGE plpgsql"""
        )
        op.execute(
            'CREATE TRIGGER "tito_training_source_tombstone_before_delete" '
            'BEFORE DELETE ON "tito_training_sources" '
            "FOR EACH ROW EXECUTE FUNCTION require_tito_training_source_tombstone()"
        )
        op.execute(
            """CREATE FUNCTION reject_tito_training_source_tombstone_mutation()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'TITO training source tombstones are append-only';
            END;
            $$ LANGUAGE plpgsql"""
        )
        op.execute(
            'CREATE TRIGGER "tito_training_source_tombstones_immutable" '
            'BEFORE UPDATE OR DELETE ON "tito_training_source_tombstones" '
            "FOR EACH ROW EXECUTE FUNCTION "
            "reject_tito_training_source_tombstone_mutation()"
        )
    else:
        op.execute(
            '''CREATE TRIGGER tito_training_source_tombstone_before_delete
            BEFORE DELETE ON tito_training_sources
            WHEN NOT EXISTS (
                SELECT 1 FROM tito_training_source_tombstones
                WHERE tenant_id = OLD.tenant_id
                  AND manifest_id = OLD.manifest_id
                  AND authorization_sha256 = OLD.authorization_sha256
            )
            BEGIN
                SELECT RAISE(ABORT, 'TITO training source deletion requires a tombstone');
            END'''
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "tito_training_source_tombstone_before_delete" '
            'ON "tito_training_sources"'
        )
        op.execute(
            "DROP FUNCTION IF EXISTS require_tito_training_source_tombstone()"
        )
        op.execute(
            'DROP TRIGGER IF EXISTS "tito_training_source_tombstones_immutable" '
            'ON "tito_training_source_tombstones"'
        )
        op.execute(
            "DROP FUNCTION IF EXISTS reject_tito_training_source_tombstone_mutation()"
        )
    else:
        op.execute(
            "DROP TRIGGER IF EXISTS tito_training_source_tombstone_before_delete"
        )

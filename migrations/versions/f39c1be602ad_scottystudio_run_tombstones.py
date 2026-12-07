"""Keep minimal lineage when a withdrawn family purges a ScottyStudio run."""

from alembic import op
import sqlalchemy as sa


revision = "f39c1be602ad"
down_revision = "b51e903a6df2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "scottystudio_run_tombstones",
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("run_id", sa.String(length=256), nullable=False),
        sa.Column("source_family_id", sa.String(length=256), nullable=False),
        sa.Column("record_sha256", sa.String(length=64), nullable=False),
        sa.Column("record_version", sa.String(length=128), nullable=False),
        sa.Column("purge_reason", sa.String(length=32), nullable=False),
        sa.Column("purged_at", sa.String(length=40), nullable=False),
        sa.CheckConstraint("length(record_sha256) = 64", name="ck_scottystudio_tombstone_digest"),
        sa.PrimaryKeyConstraint("tenant_id", "run_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "scottystudio_run_tombstones" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "scottystudio_run_tombstones" FORCE ROW LEVEL SECURITY')
        op.execute(
            '''CREATE POLICY tenant_isolation ON "scottystudio_run_tombstones"
            USING (tenant_id = current_setting('app.tenant_id', true))
            WITH CHECK (tenant_id = current_setting('app.tenant_id', true))'''
        )
        op.execute(
            '''CREATE FUNCTION protect_scottystudio_run_tombstone() RETURNS trigger AS $$
            BEGIN RAISE EXCEPTION 'ScottyStudio run tombstones are immutable'; END;
            $$ LANGUAGE plpgsql'''
        )
        for action in ("UPDATE", "DELETE"):
            op.execute(
                f'''CREATE TRIGGER "scottystudio_run_tombstones_immutable_{action.lower()}"
                BEFORE {action} ON "scottystudio_run_tombstones" FOR EACH ROW
                EXECUTE FUNCTION protect_scottystudio_run_tombstone()'''
            )
        op.execute(
            '''CREATE FUNCTION prevent_withdrawn_scottystudio_run_reuse() RETURNS trigger AS $$
            BEGIN
                IF EXISTS (
                    SELECT 1 FROM scottystudio_run_tombstones
                    WHERE tenant_id = NEW.tenant AND run_id = NEW.id
                ) THEN
                    RAISE EXCEPTION 'ScottyStudio run ID is tombstoned';
                END IF;
                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql'''
        )
        op.execute(
            '''CREATE TRIGGER "run_journal_scottystudio_tombstone_insert"
            BEFORE INSERT ON "run_journal" FOR EACH ROW
            EXECUTE FUNCTION prevent_withdrawn_scottystudio_run_reuse()'''
        )
    else:
        for action in ("UPDATE", "DELETE"):
            op.execute(
                f'''CREATE TRIGGER "scottystudio_run_tombstones_immutable_{action.lower()}"
                BEFORE {action.upper()} ON "scottystudio_run_tombstones"
                BEGIN SELECT RAISE(ABORT, 'ScottyStudio run tombstones are immutable'); END'''
            )
        op.execute(
            '''CREATE TRIGGER "run_journal_scottystudio_tombstone_insert"
            BEFORE INSERT ON "run_journal"
            WHEN EXISTS (
                SELECT 1 FROM scottystudio_run_tombstones
                WHERE tenant_id = NEW.tenant AND run_id = NEW.id
            )
            BEGIN SELECT RAISE(ABORT, 'ScottyStudio run ID is tombstoned'); END'''
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "run_journal_scottystudio_tombstone_insert" ON "run_journal"'
        )
        for action in ("update", "delete"):
            op.execute(
                f'DROP TRIGGER IF EXISTS "scottystudio_run_tombstones_immutable_{action}" '
                'ON "scottystudio_run_tombstones"'
            )
        op.execute(
            "DROP FUNCTION IF EXISTS prevent_withdrawn_scottystudio_run_reuse()"
        )
        op.execute("DROP FUNCTION IF EXISTS protect_scottystudio_run_tombstone()")
        op.execute(
            'DROP POLICY IF EXISTS tenant_isolation ON "scottystudio_run_tombstones"'
        )
    else:
        op.execute('DROP TRIGGER IF EXISTS "run_journal_scottystudio_tombstone_insert"')
        for action in ("update", "delete"):
            op.execute(
                f'DROP TRIGGER IF EXISTS "scottystudio_run_tombstones_immutable_{action}"'
            )
    op.drop_table("scottystudio_run_tombstones")

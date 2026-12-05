"""Add governed expiry and purge tombstones for purpose-use receipts."""

from alembic import op
import sqlalchemy as sa


revision = "5d8a2c7e4f31"
down_revision = "3c7a1d9e5b20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Nullable only for rows created before retention policy was configured; the
    # purge job treats missing deadlines as review-required and never deletes them.
    op.add_column(
        "purpose_consent_uses",
        sa.Column("retention_until", sa.String(length=40), nullable=True),
    )
    op.create_index(
        "ix_purpose_consent_uses_retention",
        "purpose_consent_uses",
        ["tenant_id", "retention_until"],
    )
    op.create_table(
        "purpose_consent_use_tombstones",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("use_id", sa.String(length=32), nullable=False),
        sa.Column("snapshot_sha256", sa.String(length=64), nullable=False),
        sa.Column("purged_at", sa.String(length=40), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "use_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "purpose_consent_uses_immutable" '
            'ON "purpose_consent_uses"'
        )
        for table in ("purpose_consent_use_tombstones",):
            op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
            op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
            op.execute(
                f'CREATE POLICY tenant_isolation ON "{table}" '
                "USING (tenant_id = current_setting('app.tenant_id', true)) "
                "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
            )
        op.execute(
            'CREATE TRIGGER "purpose_consent_uses_immutable_update" '
            'BEFORE UPDATE ON "purpose_consent_uses" '
            "FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()"
        )
        op.execute(
            '''CREATE FUNCTION purge_expired_purpose_consent_use() RETURNS trigger
            LANGUAGE plpgsql AS $$ BEGIN
                IF OLD.retention_until IS NULL OR
                   OLD.retention_until::timestamptz > statement_timestamp() THEN
                    RAISE EXCEPTION 'purpose consent use is not retention-eligible';
                END IF;
                RETURN OLD;
            END $$'''
        )
        op.execute(
            'CREATE TRIGGER "purpose_consent_uses_expiry_guard" '
            'BEFORE DELETE ON "purpose_consent_uses" '
            'FOR EACH ROW EXECUTE FUNCTION purge_expired_purpose_consent_use()'
        )
        op.execute(
            '''CREATE FUNCTION tombstone_purged_purpose_consent_use() RETURNS trigger
            LANGUAGE plpgsql AS $$ BEGIN
                INSERT INTO purpose_consent_use_tombstones
                    (tenant_id, use_id, snapshot_sha256, purged_at)
                VALUES (OLD.tenant_id, OLD.use_id, OLD.snapshot_sha256,
                        statement_timestamp()::text);
                RETURN OLD;
            END $$'''
        )
        op.execute(
            'CREATE TRIGGER "purpose_consent_uses_tombstone" '
            'AFTER DELETE ON "purpose_consent_uses" '
            'FOR EACH ROW EXECUTE FUNCTION tombstone_purged_purpose_consent_use()'
        )
    else:
        op.execute('DROP TRIGGER IF EXISTS "purpose_consent_uses_immutable_delete"')
        op.execute(
            'CREATE TRIGGER "purpose_consent_uses_expiry_guard" '
            'BEFORE DELETE ON "purpose_consent_uses" '
            "WHEN OLD.retention_until IS NULL OR "
            "julianday(OLD.retention_until) > julianday('now') "
            "BEGIN SELECT RAISE(ABORT, 'purpose consent use is not retention-eligible'); END"
        )
        op.execute(
            '''CREATE TRIGGER "purpose_consent_uses_tombstone"
            AFTER DELETE ON "purpose_consent_uses" BEGIN
                INSERT INTO purpose_consent_use_tombstones
                    (tenant_id, use_id, snapshot_sha256, purged_at)
                VALUES (OLD.tenant_id, OLD.use_id, OLD.snapshot_sha256,
                        strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now'));
            END'''
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "purpose_consent_uses_tombstone" '
            'ON "purpose_consent_uses"'
        )
        op.execute(
            'DROP TRIGGER IF EXISTS "purpose_consent_uses_expiry_guard" '
            'ON "purpose_consent_uses"'
        )
        op.execute(
            'DROP TRIGGER IF EXISTS "purpose_consent_uses_immutable_update" '
            'ON "purpose_consent_uses"'
        )
        op.execute("DROP FUNCTION IF EXISTS tombstone_purged_purpose_consent_use()")
        op.execute("DROP FUNCTION IF EXISTS purge_expired_purpose_consent_use()")
        op.execute(
            'DROP POLICY IF EXISTS tenant_isolation ON "purpose_consent_use_tombstones"'
        )
        op.execute(
            'CREATE TRIGGER "purpose_consent_uses_immutable" '
            'BEFORE UPDATE OR DELETE ON "purpose_consent_uses" '
            "FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()"
        )
    else:
        for trigger in (
            "purpose_consent_uses_tombstone",
            "purpose_consent_uses_expiry_guard",
        ):
            op.execute(f'DROP TRIGGER IF EXISTS "{trigger}"')
        op.execute(
            'CREATE TRIGGER "purpose_consent_uses_immutable_delete" '
            'BEFORE DELETE ON "purpose_consent_uses" '
            "BEGIN SELECT RAISE(ABORT, 'purpose consent records are immutable'); END"
        )
    op.drop_table("purpose_consent_use_tombstones")
    op.drop_index(
        "ix_purpose_consent_uses_retention", table_name="purpose_consent_uses"
    )
    op.drop_column("purpose_consent_uses", "retention_until")

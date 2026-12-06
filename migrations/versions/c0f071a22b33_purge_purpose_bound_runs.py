"""Guard purpose-bound run deletion with revocation/expiry tombstones."""

from alembic import op


revision = "c0f071a22b33"
down_revision = "b71c5d92a406"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            '''CREATE FUNCTION guard_purpose_bound_run_delete() RETURNS trigger AS $$
            DECLARE binding json;
            BEGIN
                binding := OLD.document->'purpose_binding';
                IF binding IS NULL OR json_typeof(binding) = 'null' THEN
                    RETURN OLD;
                END IF;
                IF NOT EXISTS (
                    SELECT 1 FROM product_artifact_tombstones t
                    WHERE t.tenant_id = OLD.tenant
                      AND t.artifact_kind = 'purpose_bound_runs'
                      AND t.artifact_id = OLD.id
                ) THEN
                    RAISE EXCEPTION 'purpose-bound run tombstone is required';
                END IF;
                IF NOT (
                    EXISTS (
                        SELECT 1 FROM source_family_withdrawals w
                        WHERE w.tenant_id = OLD.tenant
                          AND w.source_family_id = binding->>'source_family_id'
                    )
                    OR EXISTS (
                        SELECT 1
                        FROM json_array_elements(binding->'grant_bindings') AS b(grant_binding)
                        JOIN purpose_consent_grants g
                          ON g.tenant_id = OLD.tenant AND g.grant_id = b.grant_binding->>'grant_id'
                        LEFT JOIN purpose_consent_withdrawals w
                          ON w.tenant_id = g.tenant_id AND w.grant_id = g.grant_id
                        WHERE w.grant_id IS NOT NULL OR g.expires_at::timestamptz <= statement_timestamp()
                    )
                    OR (binding->>'retention_until')::timestamptz <= statement_timestamp()
                ) THEN
                    RAISE EXCEPTION 'purpose-bound run is not eligible for deletion';
                END IF;
                RETURN OLD;
            END;
            $$ LANGUAGE plpgsql'''
        )
        op.execute(
            '''CREATE FUNCTION prevent_purpose_bound_run_reuse() RETURNS trigger AS $$
            BEGIN
                IF EXISTS (
                       SELECT 1 FROM product_artifact_tombstones t
                       WHERE t.tenant_id = NEW.tenant
                         AND t.artifact_kind = 'purpose_bound_runs'
                         AND t.artifact_id = NEW.id
                   ) THEN
                    RAISE EXCEPTION 'purpose-bound run ID is tombstoned';
                END IF;
                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql'''
        )
        op.execute(
            '''CREATE TRIGGER "run_journal_purpose_bound_delete"
            BEFORE DELETE ON "run_journal" FOR EACH ROW
            EXECUTE FUNCTION guard_purpose_bound_run_delete()'''
        )
        op.execute(
            '''CREATE TRIGGER "run_journal_purpose_bound_no_reuse"
            BEFORE INSERT ON "run_journal" FOR EACH ROW
            EXECUTE FUNCTION prevent_purpose_bound_run_reuse()'''
        )
    else:
        op.execute(
            '''CREATE TRIGGER "run_journal_purpose_bound_delete"
            BEFORE DELETE ON "run_journal"
            WHEN json_extract(OLD.document, '$.purpose_binding') IS NOT NULL AND (
              NOT EXISTS (
                SELECT 1 FROM product_artifact_tombstones t
                WHERE t.tenant_id = OLD.tenant AND t.artifact_kind = 'purpose_bound_runs'
                  AND t.artifact_id = OLD.id
              ) OR NOT (
                EXISTS (
                  SELECT 1 FROM source_family_withdrawals w
                  WHERE w.tenant_id = OLD.tenant
                    AND w.source_family_id = json_extract(OLD.document, '$.purpose_binding.source_family_id')
                ) OR EXISTS (
                  SELECT 1 FROM json_each(OLD.document, '$.purpose_binding.grant_bindings') b
                  JOIN purpose_consent_grants g ON g.tenant_id = OLD.tenant
                    AND g.grant_id = json_extract(b.value, '$.grant_id')
                  LEFT JOIN purpose_consent_withdrawals w ON w.tenant_id = g.tenant_id
                    AND w.grant_id = g.grant_id
                  WHERE w.grant_id IS NOT NULL OR julianday(g.expires_at) <= julianday('now')
                ) OR julianday(json_extract(OLD.document, '$.purpose_binding.retention_until'))
                     <= julianday('now')
              )
            )
            BEGIN SELECT RAISE(ABORT, 'purpose-bound run requires inactive authority and tombstone'); END'''
        )
        op.execute(
            '''CREATE TRIGGER "run_journal_purpose_bound_no_reuse"
            BEFORE INSERT ON "run_journal"
            WHEN EXISTS (
                SELECT 1 FROM product_artifact_tombstones t
                WHERE t.tenant_id = NEW.tenant AND t.artifact_kind = 'purpose_bound_runs'
                  AND t.artifact_id = NEW.id
              )
            BEGIN SELECT RAISE(ABORT, 'purpose-bound run ID is tombstoned'); END'''
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP TRIGGER IF EXISTS "run_journal_purpose_bound_delete" ON "run_journal"')
        op.execute('DROP TRIGGER IF EXISTS "run_journal_purpose_bound_no_reuse" ON "run_journal"')
        op.execute("DROP FUNCTION IF EXISTS guard_purpose_bound_run_delete()")
        op.execute("DROP FUNCTION IF EXISTS prevent_purpose_bound_run_reuse()")
    else:
        op.execute('DROP TRIGGER IF EXISTS "run_journal_purpose_bound_delete"')
        op.execute('DROP TRIGGER IF EXISTS "run_journal_purpose_bound_no_reuse"')

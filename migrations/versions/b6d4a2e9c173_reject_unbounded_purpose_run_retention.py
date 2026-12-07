"""Require parseable expiry for purpose-bound run deletion."""

from alembic import op


revision = "b6d4a2e9c173"
down_revision = "f3a7c2d9e641"
branch_labels = None
depends_on = None


_FUNCTION = '''CREATE OR REPLACE FUNCTION guard_purpose_bound_run_delete() RETURNS trigger AS $$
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
        OR (
            binding->>'retention_until' IS NOT NULL
            AND (binding->>'retention_until')::timestamptz <= statement_timestamp()
        )
    ) THEN
        RAISE EXCEPTION 'purpose-bound run is not eligible for deletion';
    END IF;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql'''


_SQLITE_TRIGGER = '''CREATE TRIGGER "run_journal_purpose_bound_delete"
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
    ) OR (
      json_extract(OLD.document, '$.purpose_binding.retention_until') IS NOT NULL
      AND julianday(json_extract(OLD.document, '$.purpose_binding.retention_until')) IS NOT NULL
      AND julianday(json_extract(OLD.document, '$.purpose_binding.retention_until')) <= julianday('now')
    )
  )
)
BEGIN SELECT RAISE(ABORT, 'purpose-bound run requires inactive authority and tombstone'); END'''


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(_FUNCTION)
    else:
        op.execute('DROP TRIGGER IF EXISTS "run_journal_purpose_bound_delete"')
        op.execute(_SQLITE_TRIGGER)


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(_FUNCTION.replace(
            "binding->>'retention_until' IS NOT NULL\n            AND ", ""
        ))
    else:
        op.execute('DROP TRIGGER IF EXISTS "run_journal_purpose_bound_delete"')
        # Downgrade restores the prior rule, including its NULL comparison behavior.
        op.execute(_SQLITE_TRIGGER.replace(
            "json_extract(OLD.document, '$.purpose_binding.retention_until') IS NOT NULL\n      AND julianday(json_extract(OLD.document, '$.purpose_binding.retention_until')) IS NOT NULL\n      AND ",
            "",
        ))

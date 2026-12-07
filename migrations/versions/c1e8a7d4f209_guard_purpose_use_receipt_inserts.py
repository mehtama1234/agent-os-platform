"""Validate purpose-use receipt identity, time bounds, and active grant at insert."""

from alembic import op
from migrations.purpose_use_receipt_guard import _SQLITE_TRIGGER


revision = "c1e8a7d4f209"
down_revision = "b6d4a2e9c173"
branch_labels = None
depends_on = None


_POSTGRES_FUNCTION = "CREATE FUNCTION guard_purpose_consent_use_insert() RETURNS trigger AS $$\nDECLARE grant_expiry text;\nDECLARE grant_start text;\nDECLARE grant_source_ref text;\nDECLARE grant_purpose text;\nDECLARE registered_family text;\nDECLARE family_product text;\nDECLARE family_source_ref text;\nBEGIN\n    IF NEW.use_id !~ '^[0-9a-f]{32}$'\n       OR NEW.snapshot_sha256 !~ '^[0-9a-f]{64}$'\n       OR NEW.authorized_at::timestamptz IS NULL\n       OR NEW.retention_until IS NULL\n       OR NEW.retention_until::timestamptz <= NEW.authorized_at::timestamptz THEN\n        RAISE EXCEPTION 'purpose consent use identity or time bounds are invalid';\n    END IF;\n\n    SELECT g.expires_at, g.granted_at, g.source_ref, g.purpose\n    INTO grant_expiry, grant_start, grant_source_ref, grant_purpose\n    FROM purpose_consent_grants g\n    WHERE g.tenant_id = NEW.tenant_id AND g.grant_id = NEW.grant_id\n    FOR UPDATE;\n    IF NOT FOUND\n       OR grant_expiry::timestamptz <= NEW.authorized_at::timestamptz\n       OR grant_start::timestamptz > NEW.authorized_at::timestamptz\n       OR NEW.authorized_at::timestamptz > statement_timestamp() + interval '1 second' THEN\n        RAISE EXCEPTION 'purpose consent use timestamp must fall within the grant active interval';\n    END IF;\n    IF NOT (\n        (NEW.operation IN ('citedesk.query', 'citedesk.policy.resolve', 'citedesk.verify')\n            AND grant_purpose = 'evaluation')\n        OR (NEW.operation = 'citedesk.evidence.persist'\n            AND grant_purpose IN ('evaluation', 'retention'))\n        OR (NEW.operation = 'vaultops_study_enrollment'\n            AND grant_purpose IN ('evaluation', 'retention'))\n        OR (NEW.operation = 'supervised_run'\n            AND grant_purpose IN ('evaluation', 'retention'))\n        OR (NEW.operation = 'training.tito_manifest'\n            AND grant_purpose IN ('training', 'retention', 'inference', 'provider_processing'))\n    ) THEN\n        RAISE EXCEPTION 'purpose consent use operation does not match the grant purpose';\n    END IF;\n    IF EXISTS (\n        SELECT 1 FROM purpose_consent_withdrawals w\n        WHERE w.tenant_id = NEW.tenant_id AND w.grant_id = NEW.grant_id\n    ) THEN\n        RAISE EXCEPTION 'purpose consent use cannot cite a withdrawn grant';\n    END IF;\n    IF NEW.source_family_id IS NOT NULL THEN\n        IF NEW.operation LIKE 'citedesk.%' THEN\n            family_product := 'citedesk';\n            family_source_ref := grant_source_ref;\n        ELSIF NEW.operation = 'vaultops_study_enrollment' THEN\n            family_product := 'vaultops';\n            family_source_ref := grant_source_ref;\n        ELSIF NEW.operation = 'training.tito_manifest' THEN\n            family_product := 'vaultops';\n            family_source_ref := NULL;\n        ELSIF NEW.operation = 'supervised_run' THEN\n            family_product := 'any';\n            family_source_ref := grant_source_ref;\n        END IF;\n        SELECT r.source_family_id INTO registered_family\n        FROM source_family_registrations r\n        WHERE r.tenant_id = NEW.tenant_id\n          AND r.source_family_id = NEW.source_family_id\n        FOR UPDATE;\n        IF NOT FOUND OR EXISTS (\n            SELECT 1 FROM source_family_withdrawals fw\n            WHERE fw.tenant_id = NEW.tenant_id\n              AND fw.source_family_id = NEW.source_family_id\n        ) THEN\n            RAISE EXCEPTION 'family-bound purpose consent use requires an active matching source authorization';\n        END IF;\n        IF NEW.operation LIKE 'citedesk.%' OR NEW.operation = 'vaultops_study_enrollment' THEN\n            IF NOT EXISTS (\n                SELECT 1 FROM source_family_source_authorizations a\n                WHERE a.tenant_id = NEW.tenant_id\n                  AND a.source_family_id = NEW.source_family_id\n                  AND a.source_ref = family_source_ref\n                  AND a.source_sha256 IS NOT NULL\n            ) OR (NEW.operation = 'vaultops_study_enrollment' AND (\n                SELECT count(*) FROM source_family_source_authorizations a\n                WHERE a.tenant_id = NEW.tenant_id\n                  AND a.source_family_id = NEW.source_family_id\n            ) < 2) THEN\n                RAISE EXCEPTION 'family-bound purpose consent use requires an active matching source authorization';\n            END IF;\n        ELSIF NOT EXISTS (\n            SELECT 1 FROM source_family_members m\n            WHERE m.tenant_id = NEW.tenant_id\n              AND m.source_family_id = NEW.source_family_id\n              AND (m.product = family_product OR (\n                  family_product = 'any'\n                  AND m.product IN ('forgeproof', 'vaultops', 'citedesk', 'scottystudio')\n              ))\n              AND m.source_sha256 IS NOT NULL\n              AND ((family_source_ref IS NULL AND m.source_ref IS NOT NULL)\n                   OR m.source_ref = family_source_ref)\n        ) THEN\n            RAISE EXCEPTION 'family-bound purpose consent use requires an active matching source member';\n        END IF;\n    END IF;\n    RETURN NEW;\nEND $$ LANGUAGE plpgsql"


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(_POSTGRES_FUNCTION)
        op.execute(
            'CREATE TRIGGER "purpose_consent_uses_insert_guard" '
            'BEFORE INSERT ON "purpose_consent_uses" '
            'FOR EACH ROW EXECUTE FUNCTION guard_purpose_consent_use_insert()'
        )
    else:
        op.execute(_SQLITE_TRIGGER)

def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "purpose_consent_uses_insert_guard" '
            'ON "purpose_consent_uses"'
        )
        op.execute("DROP FUNCTION IF EXISTS guard_purpose_consent_use_insert()")
    else:
        op.execute('DROP TRIGGER IF EXISTS "purpose_consent_uses_insert_guard"')

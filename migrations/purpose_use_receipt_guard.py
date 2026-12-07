"""Current purpose-use receipt database guard definitions."""

_POSTGRES_FUNCTION = """CREATE FUNCTION guard_purpose_consent_use_insert() RETURNS trigger AS $$
DECLARE grant_expiry text;
DECLARE grant_start text;
DECLARE grant_source_ref text;
DECLARE grant_purpose text;
DECLARE registered_family text;
DECLARE family_product text;
DECLARE family_source_ref text;
BEGIN
    IF NEW.use_id !~ '^[0-9a-f]{32}$'
       OR NEW.snapshot_sha256 !~ '^[0-9a-f]{64}$'
       OR NEW.authorized_at::timestamptz IS NULL
       OR NEW.retention_until IS NULL
       OR NEW.retention_until::timestamptz <= NEW.authorized_at::timestamptz THEN
        RAISE EXCEPTION 'purpose consent use identity or time bounds are invalid';
    END IF;

    SELECT g.expires_at, g.granted_at, g.source_ref, g.purpose
    INTO grant_expiry, grant_start, grant_source_ref, grant_purpose
    FROM purpose_consent_grants g
    WHERE g.tenant_id = NEW.tenant_id AND g.grant_id = NEW.grant_id
    FOR UPDATE;
    IF NOT FOUND
       OR grant_expiry::timestamptz <= NEW.authorized_at::timestamptz
       OR grant_start::timestamptz > NEW.authorized_at::timestamptz
       OR NEW.authorized_at::timestamptz > statement_timestamp() + interval '1 second' THEN
        RAISE EXCEPTION 'purpose consent use timestamp must fall within the grant active interval';
    END IF;
    IF NOT (
        (NEW.operation IN ('citedesk.query', 'citedesk.policy.resolve', 'citedesk.verify')
            AND grant_purpose = 'evaluation')
        OR (NEW.operation = 'citedesk.evidence.persist'
            AND grant_purpose IN ('evaluation', 'retention'))
        OR (NEW.operation = 'vaultops_study_enrollment'
            AND grant_purpose IN ('evaluation', 'retention'))
        OR (NEW.operation = 'supervised_run'
            AND grant_purpose IN ('evaluation', 'retention'))
        OR (NEW.operation = 'training.tito_manifest'
            AND grant_purpose IN ('training', 'retention', 'inference', 'provider_processing'))
    ) THEN
        RAISE EXCEPTION 'purpose consent use operation does not match the grant purpose';
    END IF;
    IF EXISTS (
        SELECT 1 FROM purpose_consent_withdrawals w
        WHERE w.tenant_id = NEW.tenant_id AND w.grant_id = NEW.grant_id
    ) THEN
        RAISE EXCEPTION 'purpose consent use cannot cite a withdrawn grant';
    END IF;
    IF NEW.source_family_id IS NOT NULL THEN
        IF NEW.operation LIKE 'citedesk.%' THEN
            family_product := 'citedesk';
            family_source_ref := grant_source_ref;
        ELSIF NEW.operation = 'vaultops_study_enrollment' THEN
            family_product := 'vaultops';
            family_source_ref := grant_source_ref;
        ELSIF NEW.operation = 'training.tito_manifest' THEN
            family_product := 'vaultops';
            family_source_ref := NULL;
        ELSIF NEW.operation = 'supervised_run' THEN
            family_product := 'any';
            family_source_ref := grant_source_ref;
        END IF;
        SELECT r.source_family_id INTO registered_family
        FROM source_family_registrations r
        WHERE r.tenant_id = NEW.tenant_id
          AND r.source_family_id = NEW.source_family_id
        FOR UPDATE;
        IF NOT FOUND OR EXISTS (
            SELECT 1 FROM source_family_withdrawals fw
            WHERE fw.tenant_id = NEW.tenant_id
              AND fw.source_family_id = NEW.source_family_id
        ) THEN
            RAISE EXCEPTION 'family-bound purpose consent use requires an active matching source authorization';
        END IF;
        IF NEW.operation LIKE 'citedesk.%' OR NEW.operation = 'vaultops_study_enrollment' THEN
            IF NOT EXISTS (
                SELECT 1 FROM source_family_source_authorizations a
                WHERE a.tenant_id = NEW.tenant_id
                  AND a.source_family_id = NEW.source_family_id
                  AND a.source_ref = family_source_ref
                  AND a.source_sha256 IS NOT NULL
            ) OR (NEW.operation = 'vaultops_study_enrollment' AND (
                SELECT count(*) FROM source_family_source_authorizations a
                WHERE a.tenant_id = NEW.tenant_id
                  AND a.source_family_id = NEW.source_family_id
            ) < 2) THEN
                RAISE EXCEPTION 'family-bound purpose consent use requires an active matching source authorization';
            END IF;
        ELSIF NOT EXISTS (
            SELECT 1 FROM source_family_members m
            WHERE m.tenant_id = NEW.tenant_id
              AND m.source_family_id = NEW.source_family_id
              AND (m.product = family_product OR (
                  family_product = 'any'
                  AND m.product IN ('forgeproof', 'vaultops', 'citedesk', 'scottystudio')
              ))
              AND m.source_sha256 IS NOT NULL
              AND ((family_source_ref IS NULL AND m.source_ref IS NOT NULL)
                   OR m.source_ref = family_source_ref)
        ) THEN
            RAISE EXCEPTION 'family-bound purpose consent use requires an active matching source member';
        END IF;
    END IF;
    RETURN NEW;
END $$ LANGUAGE plpgsql"""

_SQLITE_TRIGGER = """CREATE TRIGGER "purpose_consent_uses_insert_guard"
            BEFORE INSERT ON "purpose_consent_uses"
            WHEN NEW.use_id NOT GLOB '[0-9a-f]*'
              OR length(NEW.use_id) != 32
              OR NEW.use_id GLOB '*[^0-9a-f]*'
              OR NEW.snapshot_sha256 NOT GLOB '[0-9a-f]*'
              OR length(NEW.snapshot_sha256) != 64
              OR NEW.snapshot_sha256 GLOB '*[^0-9a-f]*'
              OR NEW.retention_until IS NULL
              OR julianday(NEW.authorized_at) IS NULL
              OR julianday(NEW.retention_until) IS NULL
              OR julianday(NEW.retention_until) <= julianday(NEW.authorized_at)
              OR NOT EXISTS (
                  SELECT 1 FROM purpose_consent_grants g
                  WHERE g.tenant_id = NEW.tenant_id
                    AND g.grant_id = NEW.grant_id
                    AND julianday(g.expires_at) IS NOT NULL
                    AND julianday(g.expires_at) > julianday(NEW.authorized_at)
                    AND julianday(g.granted_at) IS NOT NULL
                    AND julianday(g.granted_at) <= julianday(NEW.authorized_at)
                    AND julianday(NEW.authorized_at) <= julianday('now', '+1 second')
                    AND (
                        (NEW.operation IN ('citedesk.query', 'citedesk.policy.resolve', 'citedesk.verify')
                            AND g.purpose = 'evaluation')
                        OR (NEW.operation = 'citedesk.evidence.persist'
                            AND g.purpose IN ('evaluation', 'retention'))
                        OR (NEW.operation = 'vaultops_study_enrollment'
                            AND g.purpose IN ('evaluation', 'retention'))
                        OR (NEW.operation = 'supervised_run'
                            AND g.purpose IN ('evaluation', 'retention'))
                        OR (NEW.operation = 'training.tito_manifest'
                            AND g.purpose IN ('training', 'retention', 'inference', 'provider_processing'))
                    )
                    AND NOT EXISTS (
                        SELECT 1 FROM purpose_consent_withdrawals w
                        WHERE w.tenant_id = NEW.tenant_id
                          AND w.grant_id = NEW.grant_id
                    )
              )
              OR (NEW.source_family_id IS NOT NULL AND NOT (
                  EXISTS (SELECT 1 FROM source_family_registrations r
                      WHERE r.tenant_id = NEW.tenant_id
                        AND r.source_family_id = NEW.source_family_id)
                  AND NOT EXISTS (SELECT 1 FROM source_family_withdrawals fw
                      WHERE fw.tenant_id = NEW.tenant_id
                        AND fw.source_family_id = NEW.source_family_id)
                  AND (
                      ((NEW.operation LIKE 'citedesk.%'
                        OR NEW.operation = 'vaultops_study_enrollment')
                       AND EXISTS (
                           SELECT 1 FROM source_family_source_authorizations a
                           JOIN purpose_consent_grants g
                             ON g.tenant_id = NEW.tenant_id AND g.grant_id = NEW.grant_id
                           WHERE a.tenant_id = NEW.tenant_id
                             AND a.source_family_id = NEW.source_family_id
                             AND a.source_ref = g.source_ref
                             AND a.source_sha256 IS NOT NULL
                       )
                       AND (NEW.operation != 'vaultops_study_enrollment' OR (
                           SELECT count(*) FROM source_family_source_authorizations a
                           WHERE a.tenant_id = NEW.tenant_id
                             AND a.source_family_id = NEW.source_family_id
                       ) >= 2))
                      OR (NEW.operation NOT LIKE 'citedesk.%'
                          AND NEW.operation != 'vaultops_study_enrollment'
                          AND EXISTS (
                              SELECT 1 FROM source_family_members m
                              JOIN purpose_consent_grants g
                                ON g.tenant_id = NEW.tenant_id AND g.grant_id = NEW.grant_id
                              WHERE m.tenant_id = NEW.tenant_id
                                AND m.source_family_id = NEW.source_family_id
                                AND m.source_sha256 IS NOT NULL
                                AND ((NEW.operation = 'training.tito_manifest'
                                      AND m.product = 'vaultops' AND m.source_ref IS NOT NULL)
                                     OR (NEW.operation = 'supervised_run'
                                      AND m.product IN ('forgeproof', 'vaultops', 'citedesk', 'scottystudio')
                                      AND m.source_ref = g.source_ref))
                          ))
                  )
              ))
            BEGIN
                SELECT RAISE(ABORT, 'purpose consent use requires valid identity, time bounds, an active grant, and matching purpose');
            END"""

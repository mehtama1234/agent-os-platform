"""Require a matching start event before finishing withdrawal cleanup."""

from alembic import op


revision = "b8c5d7a2e641"
down_revision = "a7c3e91b5d20"
branch_labels = None
depends_on = None


_POSTGRES_FUNCTION = """
CREATE FUNCTION guard_purpose_withdrawal_cleanup_event() RETURNS trigger AS $$
DECLARE matched_target text;
BEGIN
    IF NEW.event_type = 'started' AND NEW.target_type = 'purpose_grant' THEN
        SELECT withdrawal.grant_id INTO matched_target
        FROM purpose_consent_withdrawals withdrawal
        WHERE withdrawal.tenant_id = NEW.tenant_id
          AND withdrawal.grant_id = NEW.target_id
        FOR KEY SHARE;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'started cleanup event requires a matching purpose-grant withdrawal';
        END IF;
    ELSIF NEW.event_type = 'started' AND NEW.target_type = 'source_family' THEN
        SELECT withdrawal.source_family_id INTO matched_target
        FROM source_family_withdrawals withdrawal
        WHERE withdrawal.tenant_id = NEW.tenant_id
          AND withdrawal.source_family_id = NEW.target_id
        FOR KEY SHARE;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'started cleanup event requires a matching source-family withdrawal';
        END IF;
    ELSIF NEW.event_type = 'finished' THEN
        SELECT started.target_id INTO matched_target
        FROM purpose_withdrawal_cleanup_attempts started
        WHERE started.tenant_id = NEW.tenant_id
          AND started.attempt_id = NEW.attempt_id
          AND started.event_type = 'started'
          AND started.target_type = NEW.target_type
          AND started.target_id = NEW.target_id
          AND started.schema_revision = NEW.schema_revision
          AND started.started_at = NEW.started_at
          AND started.status = 'running'
        FOR KEY SHARE;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'finished withdrawal cleanup event requires a matching start event';
        END IF;
    END IF;
    RETURN NEW;
END $$ LANGUAGE plpgsql
"""


_SQLITE_TRIGGER = """
CREATE TRIGGER purpose_withdrawal_cleanup_event_guard
BEFORE INSERT ON purpose_withdrawal_cleanup_attempts
WHEN
    (NEW.event_type = 'started' AND (
        (NEW.target_type = 'purpose_grant' AND NOT EXISTS (
            SELECT 1 FROM purpose_consent_withdrawals withdrawal
            WHERE withdrawal.tenant_id = NEW.tenant_id
              AND withdrawal.grant_id = NEW.target_id
        ))
        OR (NEW.target_type = 'source_family' AND NOT EXISTS (
            SELECT 1 FROM source_family_withdrawals withdrawal
            WHERE withdrawal.tenant_id = NEW.tenant_id
              AND withdrawal.source_family_id = NEW.target_id
        ))
    ))
    OR (NEW.event_type = 'finished' AND NOT EXISTS (
        SELECT 1 FROM purpose_withdrawal_cleanup_attempts started
        WHERE started.tenant_id = NEW.tenant_id
          AND started.attempt_id = NEW.attempt_id
          AND started.event_type = 'started'
          AND started.target_type = NEW.target_type
          AND started.target_id = NEW.target_id
          AND started.schema_revision = NEW.schema_revision
          AND started.started_at = NEW.started_at
          AND started.status = 'running'
    ))
BEGIN
    SELECT RAISE(ABORT, 'withdrawal cleanup event requires a matching withdrawal or start event');
END
"""


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(_POSTGRES_FUNCTION)
        op.execute(
            'CREATE TRIGGER "purpose_withdrawal_cleanup_event_guard" '
            'BEFORE INSERT ON "purpose_withdrawal_cleanup_attempts" '
            "FOR EACH ROW EXECUTE FUNCTION guard_purpose_withdrawal_cleanup_event()"
        )
    else:
        op.execute(_SQLITE_TRIGGER)


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "purpose_withdrawal_cleanup_event_guard" '
            'ON "purpose_withdrawal_cleanup_attempts"'
        )
        op.execute("DROP FUNCTION IF EXISTS guard_purpose_withdrawal_cleanup_event()")
    else:
        op.execute("DROP TRIGGER IF EXISTS purpose_withdrawal_cleanup_event_guard")

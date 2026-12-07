"""Reject malformed SQLite purpose-use retention deadlines during deletion."""

from alembic import op


revision = "f3a7c2d9e641"
down_revision = "e7c91d3a4f20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        op.execute('DROP TRIGGER IF EXISTS "purpose_consent_uses_expiry_guard"')
        op.execute(
            '''CREATE TRIGGER "purpose_consent_uses_expiry_guard"
            BEFORE DELETE ON "purpose_consent_uses"
            WHEN OLD.retention_until IS NULL
              OR julianday(OLD.retention_until) IS NULL
              OR julianday(OLD.retention_until) > julianday('now')
            BEGIN
                SELECT RAISE(ABORT, 'purpose consent use is not retention-eligible');
            END'''
        )


def downgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        op.execute('DROP TRIGGER IF EXISTS "purpose_consent_uses_expiry_guard"')
        op.execute(
            '''CREATE TRIGGER "purpose_consent_uses_expiry_guard"
            BEFORE DELETE ON "purpose_consent_uses"
            WHEN OLD.retention_until IS NULL
              OR julianday(OLD.retention_until) > julianday('now')
            BEGIN
                SELECT RAISE(ABORT, 'purpose consent use is not retention-eligible');
            END'''
        )

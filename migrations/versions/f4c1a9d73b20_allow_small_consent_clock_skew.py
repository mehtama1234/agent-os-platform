"""Allow one second of app/database clock skew for consent receipts."""

from alembic import op

from migrations.purpose_use_receipt_guard import _POSTGRES_FUNCTION, _SQLITE_TRIGGER


revision = "f4c1a9d73b20"
down_revision = "e31c6a9b4d20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(_POSTGRES_FUNCTION.replace("CREATE FUNCTION", "CREATE OR REPLACE FUNCTION", 1))
        op.execute(
            'DROP TRIGGER IF EXISTS "purpose_consent_uses_insert_guard" '
            'ON "purpose_consent_uses"'
        )
        op.execute(
            'CREATE TRIGGER "purpose_consent_uses_insert_guard" '
            'BEFORE INSERT ON "purpose_consent_uses" '
            'FOR EACH ROW EXECUTE FUNCTION guard_purpose_consent_use_insert()'
        )
    else:
        op.execute('DROP TRIGGER IF EXISTS "purpose_consent_uses_insert_guard"')
        op.execute(_SQLITE_TRIGGER)


def downgrade() -> None:
    # The previous trigger was stricter and could reject legitimate receipts
    # when SQLite's millisecond clock rounded behind the application clock.
    # Keep the safer tolerance on downgrade rather than restoring that defect.
    pass

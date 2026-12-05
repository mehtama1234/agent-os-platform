"""Protect purpose-use purge tombstones from mutation."""

from alembic import op


revision = "7e1c4b9a2d60"
down_revision = "5d8a2c7e4f31"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'CREATE TRIGGER "purpose_consent_use_tombstones_immutable" '
            'BEFORE UPDATE OR DELETE ON "purpose_consent_use_tombstones" '
            "FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()"
        )
    else:
        op.execute(
            'CREATE TRIGGER "purpose_consent_use_tombstones_immutable_update" '
            'BEFORE UPDATE ON "purpose_consent_use_tombstones" '
            "BEGIN SELECT RAISE(ABORT, 'purpose consent tombstones are immutable'); END"
        )
        op.execute(
            'CREATE TRIGGER "purpose_consent_use_tombstones_immutable_delete" '
            'BEFORE DELETE ON "purpose_consent_use_tombstones" '
            "BEGIN SELECT RAISE(ABORT, 'purpose consent tombstones are immutable'); END"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "purpose_consent_use_tombstones_immutable" '
            'ON "purpose_consent_use_tombstones"'
        )
    else:
        op.execute('DROP TRIGGER IF EXISTS "purpose_consent_use_tombstones_immutable_update"')
        op.execute('DROP TRIGGER IF EXISTS "purpose_consent_use_tombstones_immutable_delete"')

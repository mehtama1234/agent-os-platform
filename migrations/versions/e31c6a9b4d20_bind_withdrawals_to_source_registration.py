"""Bind source-family withdrawals to their immutable registration digest."""

from alembic import op
import sqlalchemy as sa


revision = "e31c6a9b4d20"
down_revision = "d8a2f6c419b0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    is_postgresql = op.get_bind().dialect.name == "postgresql"
    op.add_column(
        "source_family_withdrawals",
        sa.Column("registration_sha256", sa.String(length=64), nullable=True),
    )
    if is_postgresql:
        op.execute(
            'ALTER TABLE "source_family_withdrawals" '
            'DISABLE TRIGGER "source_family_withdrawals_append_only"'
        )
    else:
        op.execute("DROP TRIGGER IF EXISTS source_family_withdrawals_append_only_update")
        op.execute("DROP TRIGGER IF EXISTS source_family_withdrawals_append_only_delete")
    op.execute(
        """
        UPDATE source_family_withdrawals AS withdrawal
        SET registration_sha256 = registration.registration_sha256
        FROM source_family_registrations AS registration
        WHERE registration.tenant_id = withdrawal.tenant_id
          AND registration.source_family_id = withdrawal.source_family_id
        """
    )
    if is_postgresql:
        op.execute(
            'ALTER TABLE "source_family_withdrawals" '
            'ENABLE TRIGGER "source_family_withdrawals_append_only"'
        )
        op.alter_column(
            "source_family_withdrawals", "registration_sha256", nullable=False
        )
        op.create_check_constraint(
            "ck_source_family_withdrawal_registration_digest_length",
            "source_family_withdrawals",
            "length(registration_sha256) = 64",
        )
    else:
        # SQLite cannot add NOT NULL/CHECK to a populated table without a
        # batch rebuild. Other append-only-table triggers reference this table,
        # so keep the column nullable in SQLite and enforce it at insert.
        op.execute(
            '''CREATE TRIGGER source_family_withdrawal_registration_insert_guard
            BEFORE INSERT ON source_family_withdrawals
            WHEN NEW.registration_sha256 IS NULL OR length(NEW.registration_sha256) != 64
            BEGIN SELECT RAISE(ABORT, 'source-family withdrawal requires its registration digest'); END'''
        )
        op.execute(
            '''CREATE TRIGGER source_family_withdrawals_append_only_update
            BEFORE UPDATE ON source_family_withdrawals
            BEGIN SELECT RAISE(ABORT, 'source-family registry records are append-only'); END'''
        )
        op.execute(
            '''CREATE TRIGGER source_family_withdrawals_append_only_delete
            BEFORE DELETE ON source_family_withdrawals
            BEGIN SELECT RAISE(ABORT, 'source-family registry records are append-only'); END'''
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.drop_constraint(
            "ck_source_family_withdrawal_registration_digest_length",
            "source_family_withdrawals",
            type_="check",
        )
    else:
        op.execute("DROP TRIGGER IF EXISTS source_family_withdrawal_registration_insert_guard")
        op.execute("DROP TRIGGER IF EXISTS source_family_withdrawals_append_only_update")
        op.execute("DROP TRIGGER IF EXISTS source_family_withdrawals_append_only_delete")
    op.drop_column("source_family_withdrawals", "registration_sha256")
    if op.get_bind().dialect.name == "sqlite":
        op.execute(
            '''CREATE TRIGGER source_family_withdrawals_append_only_update
            BEFORE UPDATE ON source_family_withdrawals
            BEGIN SELECT RAISE(ABORT, 'source-family registry records are append-only'); END'''
        )
        op.execute(
            '''CREATE TRIGGER source_family_withdrawals_append_only_delete
            BEFORE DELETE ON source_family_withdrawals
            BEGIN SELECT RAISE(ABORT, 'source-family registry records are append-only'); END'''
        )

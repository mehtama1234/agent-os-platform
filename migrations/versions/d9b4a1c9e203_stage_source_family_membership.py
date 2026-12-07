"""Stage source-family authorization and append-only product membership."""

from hashlib import sha256
import json

from alembic import op
import sqlalchemy as sa


revision = "d9b4a1c9e203"
down_revision = "f4c1a9d73b20"
branch_labels = None
depends_on = None


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def upgrade() -> None:
    bind = op.get_bind()
    postgres = bind.dialect.name == "postgresql"
    op.add_column(
        "source_family_registrations",
        sa.Column("initial_members_json", sa.JSON(), nullable=True),
    )
    op.add_column(
        "source_family_withdrawals",
        sa.Column("membership_sha256", sa.String(length=64), nullable=True),
    )
    op.create_table(
        "source_family_member_extensions",
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("source_family_id", sa.String(length=256), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("previous_membership_sha256", sa.String(length=64), nullable=False),
        sa.Column("added_members_sha256", sa.String(length=64), nullable=False),
        sa.Column("added_members_json", sa.JSON(), nullable=False),
        sa.Column("extension_sha256", sa.String(length=64), nullable=False),
        sa.Column("added_by", sa.String(length=256), nullable=False),
        sa.Column("added_at", sa.String(length=40), nullable=False),
        sa.CheckConstraint("sequence >= 1", name="ck_source_family_extension_sequence_positive"),
        sa.CheckConstraint("length(previous_membership_sha256) = 64", name="ck_source_family_extension_previous_digest_length"),
        sa.CheckConstraint("length(added_members_sha256) = 64", name="ck_source_family_extension_members_digest_length"),
        sa.CheckConstraint("length(extension_sha256) = 64", name="ck_source_family_extension_digest_length"),
        sa.ForeignKeyConstraint(
            ["tenant_id", "source_family_id"],
            ["source_family_registrations.tenant_id", "source_family_registrations.source_family_id"],
        ),
        sa.PrimaryKeyConstraint("tenant_id", "source_family_id", "sequence"),
    )
    op.create_table(
        "source_family_source_authorizations",
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("source_family_id", sa.String(length=256), nullable=False),
        sa.Column("source_index", sa.Integer(), nullable=False),
        sa.Column("registration_sha256", sa.String(length=64), nullable=False),
        sa.Column("authority_ref", sa.String(length=512), nullable=False),
        sa.Column("authority_sha256", sa.String(length=64), nullable=False),
        sa.Column("authorized_by", sa.String(length=256), nullable=False),
        sa.Column("authorized_at", sa.String(length=40), nullable=False),
        sa.Column("source_ref", sa.String(length=256), nullable=False),
        sa.Column("source_sha256", sa.String(length=64), nullable=False),
        sa.Column("authorization_sha256", sa.String(length=64), nullable=False),
        sa.CheckConstraint("length(registration_sha256) = 64", name="ck_source_family_source_registration_digest_length"),
        sa.CheckConstraint("length(authority_sha256) = 64", name="ck_source_family_source_authority_digest_length"),
        sa.CheckConstraint("length(authorization_sha256) = 64", name="ck_source_family_source_authorization_digest_length"),
        sa.CheckConstraint("source_index >= 0", name="ck_source_family_source_authorization_index"),
        sa.CheckConstraint("length(source_sha256) = 64", name="ck_source_family_source_authorization_source_digest_length"),
        sa.ForeignKeyConstraint(
            ["tenant_id", "source_family_id"],
            ["source_family_registrations.tenant_id", "source_family_registrations.source_family_id"],
        ),
        sa.PrimaryKeyConstraint("tenant_id", "source_family_id", "source_index"),
        sa.UniqueConstraint("tenant_id", "source_family_id", "source_ref", "source_sha256"),
    )

    if postgres:
        op.execute('ALTER TABLE "source_family_registrations" DISABLE TRIGGER "source_family_registrations_append_only"')
        op.execute('ALTER TABLE "source_family_withdrawals" DISABLE TRIGGER "source_family_withdrawals_append_only"')
    else:
        op.execute("DROP TRIGGER IF EXISTS source_family_registrations_append_only_update")
        op.execute("DROP TRIGGER IF EXISTS source_family_withdrawals_append_only_update")

    registrations = sa.table(
        "source_family_registrations",
        sa.column("tenant_id", sa.String),
        sa.column("source_family_id", sa.String),
        sa.column("initial_members_json", sa.JSON),
    )
    members = sa.table(
        "source_family_members",
        sa.column("tenant_id", sa.String),
        sa.column("source_family_id", sa.String),
        sa.column("product", sa.String),
        sa.column("record_id", sa.String),
        sa.column("record_digest", sa.String),
        sa.column("record_version", sa.String),
        sa.column("source_ref", sa.String),
        sa.column("source_sha256", sa.String),
    )
    registration_rows = (
        [] if op.get_context().as_sql else bind.execute(
            sa.select(registrations.c.tenant_id, registrations.c.source_family_id)
        ).all()
    )
    for tenant_id, family_id in registration_rows:
        rows = bind.execute(
            sa.select(
                members.c.product,
                members.c.record_id,
                members.c.record_digest,
                members.c.record_version,
                members.c.source_ref,
                members.c.source_sha256,
            ).where(
                members.c.tenant_id == tenant_id,
                members.c.source_family_id == family_id,
            ).order_by(members.c.product, members.c.record_id)
        ).mappings().all()
        initial = [dict(row) for row in rows]
        bind.execute(
            registrations.update().where(
                registrations.c.tenant_id == tenant_id,
                registrations.c.source_family_id == family_id,
            ).values(initial_members_json=initial)
        )

    source_authorizations = sa.table(
        "source_family_source_authorizations",
        sa.column("tenant_id", sa.String),
        sa.column("source_family_id", sa.String),
        sa.column("source_index", sa.Integer),
        sa.column("registration_sha256", sa.String),
        sa.column("authority_ref", sa.String),
        sa.column("authority_sha256", sa.String),
        sa.column("authorized_by", sa.String),
        sa.column("authorized_at", sa.String),
        sa.column("source_ref", sa.String),
        sa.column("source_sha256", sa.String),
        sa.column("authorization_sha256", sa.String),
    )
    source_rows = (
        [] if op.get_context().as_sql else bind.execute(
            sa.select(
                registrations.c.tenant_id,
                registrations.c.source_family_id,
            )
        ).all()
    )
    full_registrations = sa.table(
        "source_family_registrations",
        sa.column("tenant_id", sa.String),
        sa.column("source_family_id", sa.String),
        sa.column("registration_sha256", sa.String),
        sa.column("authority_ref", sa.String),
        sa.column("authority_sha256", sa.String),
        sa.column("registered_by", sa.String),
        sa.column("registered_at", sa.String),
    )
    for tenant_id, family_id in source_rows:
        registration = bind.execute(
            sa.select(
                full_registrations.c.registration_sha256,
                full_registrations.c.authority_ref,
                full_registrations.c.authority_sha256,
                full_registrations.c.registered_by,
                full_registrations.c.registered_at,
            ).where(
                full_registrations.c.tenant_id == tenant_id,
                full_registrations.c.source_family_id == family_id,
            )
        ).mappings().one()
        candidates = bind.execute(
            sa.select(members.c.source_ref, members.c.source_sha256).where(
                members.c.tenant_id == tenant_id,
                members.c.source_family_id == family_id,
                members.c.product == "vaultops",
                members.c.source_ref.is_not(None),
            ).order_by(members.c.source_ref, members.c.source_sha256)
        ).mappings().all()
        sources = [dict(row) for row in candidates]
        if len(sources) != 2 or len({(row["source_ref"], row["source_sha256"]) for row in sources}) != 2:
            continue
        rows_to_insert = []
        for index, source in enumerate(sources):
            row = {
                "tenant_id": tenant_id,
                "source_family_id": family_id,
                "source_index": index,
                "registration_sha256": registration["registration_sha256"],
                "authority_ref": registration["authority_ref"],
                "authority_sha256": registration["authority_sha256"],
                "authorized_by": registration["registered_by"],
                "authorized_at": registration["registered_at"],
                "source_ref": source["source_ref"],
                "source_sha256": source["source_sha256"],
            }
            payload = {
                "tenant_id": tenant_id,
                "source_family_id": family_id,
                "registration_sha256": registration["registration_sha256"],
                "authority_ref": registration["authority_ref"],
                "authority_sha256": registration["authority_sha256"],
                "authorized_by": registration["registered_by"],
                "authorized_at": registration["registered_at"],
                "source_index": index,
                "source": source,
            }
            row["authorization_sha256"] = sha256(_canonical(payload).encode()).hexdigest()
            rows_to_insert.append(row)
        bind.execute(source_authorizations.insert(), rows_to_insert)

    withdrawals = sa.table(
        "source_family_withdrawals",
        sa.column("tenant_id", sa.String),
        sa.column("source_family_id", sa.String),
        sa.column("withdrawn_by", sa.String),
        sa.column("withdrawn_at", sa.String),
        sa.column("reason", sa.String),
        sa.column("registration_sha256", sa.String),
        sa.column("membership_sha256", sa.String),
        sa.column("withdrawal_sha256", sa.String),
    )
    withdrawal_rows = (
        [] if op.get_context().as_sql else bind.execute(
            sa.select(withdrawals.c.tenant_id, withdrawals.c.source_family_id)
        ).all()
    )
    for tenant_id, family_id in withdrawal_rows:
        rows = bind.execute(
            sa.select(
                members.c.product,
                members.c.record_id,
                members.c.record_digest,
                members.c.record_version,
                members.c.source_ref,
                members.c.source_sha256,
            ).where(
                members.c.tenant_id == tenant_id,
                members.c.source_family_id == family_id,
            ).order_by(members.c.product, members.c.record_id)
        ).mappings().all()
        digest = sha256(_canonical({"members": [dict(row) for row in rows]}).encode()).hexdigest()
        withdrawn = bind.execute(
            sa.select(
                withdrawals.c.withdrawn_by,
                withdrawals.c.withdrawn_at,
                withdrawals.c.reason,
                withdrawals.c.registration_sha256,
            ).where(
                withdrawals.c.tenant_id == tenant_id,
                withdrawals.c.source_family_id == family_id,
            )
        ).mappings().one()
        withdrawal_payload = {
            "tenant_id": tenant_id,
            "source_family_id": family_id,
            "withdrawn_by": withdrawn["withdrawn_by"],
            "withdrawn_at": withdrawn["withdrawn_at"],
            "reason": withdrawn["reason"],
            "registration_sha256": withdrawn["registration_sha256"],
            "membership_sha256": digest,
        }
        withdrawal_digest = sha256(_canonical(withdrawal_payload).encode()).hexdigest()
        bind.execute(
            withdrawals.update().where(
                withdrawals.c.tenant_id == tenant_id,
                withdrawals.c.source_family_id == family_id,
            ).values(
                membership_sha256=digest,
                withdrawal_sha256=withdrawal_digest,
            )
        )

    if postgres:
        op.execute('ALTER TABLE "source_family_registrations" ENABLE TRIGGER "source_family_registrations_append_only"')
        op.execute('ALTER TABLE "source_family_withdrawals" ENABLE TRIGGER "source_family_withdrawals_append_only"')
        op.alter_column("source_family_registrations", "initial_members_json", nullable=False)
        op.alter_column("source_family_withdrawals", "membership_sha256", nullable=False)
        op.create_check_constraint(
            "ck_source_family_withdrawal_membership_digest_length",
            "source_family_withdrawals",
            "length(membership_sha256) = 64",
        )
        for table in ("source_family_member_extensions", "source_family_source_authorizations"):
            op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
            op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
            op.execute(
                f'CREATE POLICY tenant_isolation ON "{table}" '
                "USING (tenant_id = current_setting('app.tenant_id', true)) "
                "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
            )
            op.execute(
                f'CREATE TRIGGER "{table}_append_only_update" '
                f'BEFORE UPDATE ON "{table}" '
                'FOR EACH ROW EXECUTE FUNCTION reject_source_family_mutation()'
            )
            op.execute(
                f'CREATE TRIGGER "{table}_append_only_delete" '
                f'BEFORE DELETE ON "{table}" '
                'FOR EACH ROW EXECUTE FUNCTION reject_source_family_mutation()'
            )
        op.execute(
            """CREATE FUNCTION reject_source_family_member_after_withdrawal() RETURNS trigger AS $$
            BEGIN
                PERFORM 1 FROM source_family_registrations r
                WHERE r.tenant_id = NEW.tenant_id
                  AND r.source_family_id = NEW.source_family_id
                FOR UPDATE;
                IF EXISTS (
                    SELECT 1 FROM source_family_withdrawals w
                    WHERE w.tenant_id = NEW.tenant_id
                      AND w.source_family_id = NEW.source_family_id
                ) THEN
                    RAISE EXCEPTION 'withdrawn source-family membership cannot be extended';
                END IF;
                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql"""
        )
        op.execute(
            'CREATE TRIGGER "source_family_member_no_post_withdrawal_insert" '
            'BEFORE INSERT ON "source_family_members" '
            'FOR EACH ROW EXECUTE FUNCTION reject_source_family_member_after_withdrawal()'
        )
        op.execute(
            'CREATE TRIGGER "source_family_authorization_no_post_withdrawal_insert" '
            'BEFORE INSERT ON "source_family_source_authorizations" '
            'FOR EACH ROW EXECUTE FUNCTION reject_source_family_member_after_withdrawal()'
        )
    else:
        op.execute(
            '''CREATE TRIGGER source_family_registrations_append_only_update
            BEFORE UPDATE ON source_family_registrations
            BEGIN SELECT RAISE(ABORT, 'source-family registry records are append-only'); END'''
        )
        op.execute(
            '''CREATE TRIGGER source_family_withdrawals_append_only_update
            BEFORE UPDATE ON source_family_withdrawals
            BEGIN SELECT RAISE(ABORT, 'source-family registry records are append-only'); END'''
        )
        op.execute(
            '''CREATE TRIGGER source_family_member_extensions_append_only_update
            BEFORE UPDATE ON source_family_member_extensions
            BEGIN SELECT RAISE(ABORT, 'source-family registry records are append-only'); END'''
        )
        op.execute(
            '''CREATE TRIGGER source_family_member_extensions_append_only_delete
            BEFORE DELETE ON source_family_member_extensions
            BEGIN SELECT RAISE(ABORT, 'source-family registry records are append-only'); END'''
        )
        op.execute(
            '''CREATE TRIGGER source_family_member_no_post_withdrawal_insert
            BEFORE INSERT ON source_family_members
            WHEN EXISTS (
                SELECT 1 FROM source_family_withdrawals w
                WHERE w.tenant_id = NEW.tenant_id
                  AND w.source_family_id = NEW.source_family_id
            )
            BEGIN SELECT RAISE(ABORT, 'withdrawn source-family membership cannot be extended'); END'''
        )
        op.execute(
            '''CREATE TRIGGER source_family_registration_members_insert_guard
            BEFORE INSERT ON source_family_registrations
            WHEN NEW.initial_members_json IS NULL
            BEGIN SELECT RAISE(ABORT, 'source-family registration requires initial members'); END'''
        )
        op.execute(
            '''CREATE TRIGGER source_family_authorization_no_post_withdrawal_insert
            BEFORE INSERT ON source_family_source_authorizations
            WHEN EXISTS (
                SELECT 1 FROM source_family_withdrawals w
                WHERE w.tenant_id = NEW.tenant_id
                  AND w.source_family_id = NEW.source_family_id
            )
            BEGIN SELECT RAISE(ABORT, 'withdrawn source-family authorization cannot be added'); END'''
        )
        op.execute(
            '''CREATE TRIGGER source_family_source_authorizations_append_only_update
            BEFORE UPDATE ON source_family_source_authorizations
            BEGIN SELECT RAISE(ABORT, 'source-family registry records are append-only'); END'''
        )
        op.execute(
            '''CREATE TRIGGER source_family_source_authorizations_append_only_delete
            BEFORE DELETE ON source_family_source_authorizations
            BEGIN SELECT RAISE(ABORT, 'source-family registry records are append-only'); END'''
        )
        op.execute(
            '''CREATE TRIGGER source_family_withdrawal_membership_insert_guard
            BEFORE INSERT ON source_family_withdrawals
            WHEN NEW.membership_sha256 IS NULL OR length(NEW.membership_sha256) != 64
            BEGIN SELECT RAISE(ABORT, 'source-family withdrawal requires its membership digest'); END'''
        )
        op.execute(
            '''CREATE TRIGGER source_family_extension_after_withdrawal_insert
            BEFORE INSERT ON source_family_member_extensions
            WHEN EXISTS (
                SELECT 1 FROM source_family_withdrawals w
                WHERE w.tenant_id = NEW.tenant_id
                  AND w.source_family_id = NEW.source_family_id
            )
            BEGIN SELECT RAISE(ABORT, 'withdrawn source-family membership cannot be extended'); END'''
        )


def downgrade() -> None:
    postgres = op.get_bind().dialect.name == "postgresql"
    if postgres:
        op.execute('DROP TRIGGER IF EXISTS "source_family_authorization_no_post_withdrawal_insert" ON "source_family_source_authorizations"')
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "source_family_member_extensions"')
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "source_family_source_authorizations"')
        op.execute('DROP TRIGGER IF EXISTS "source_family_member_no_post_withdrawal_insert" ON "source_family_members"')
        op.execute('DROP FUNCTION IF EXISTS reject_source_family_member_after_withdrawal()')
        op.drop_constraint(
            "ck_source_family_withdrawal_membership_digest_length",
            "source_family_withdrawals",
            type_="check",
        )
    else:
        for trigger in (
            "source_family_member_extensions_append_only_update",
            "source_family_member_extensions_append_only_delete",
            "source_family_source_authorizations_append_only_update",
            "source_family_source_authorizations_append_only_delete",
            "source_family_member_no_post_withdrawal_insert",
            "source_family_authorization_no_post_withdrawal_insert",
            "source_family_extension_after_withdrawal_insert",
            "source_family_registration_members_insert_guard",
            "source_family_withdrawal_membership_insert_guard",
        ):
            op.execute(f"DROP TRIGGER IF EXISTS {trigger}")
    op.drop_table("source_family_source_authorizations")
    op.drop_table("source_family_member_extensions")
    op.drop_column("source_family_withdrawals", "membership_sha256")
    op.drop_column("source_family_registrations", "initial_members_json")

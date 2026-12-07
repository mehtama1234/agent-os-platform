"""add encrypted, tenant-scoped CiteDesk evidence receipts"""

from alembic import op
import sqlalchemy as sa


revision = "d9b73a0c4e21"
down_revision = "c87a2fbd401e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "citedesk_evidence",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("evidence_id", sa.String(length=32), nullable=False),
        sa.Column("schema_version", sa.String(length=64), nullable=False),
        sa.Column("source_ref", sa.String(length=256), nullable=False),
        sa.Column("source_family_id", sa.String(length=256), nullable=False),
        sa.Column("source_sha256", sa.String(length=64), nullable=False),
        sa.Column("receipt_sha256", sa.String(length=64), nullable=False),
        sa.Column("evaluation_grant_id", sa.String(length=32), nullable=False),
        sa.Column("retention_grant_id", sa.String(length=32), nullable=False),
        sa.Column("payload_ciphertext", sa.Text(), nullable=True),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("retention_until", sa.String(), nullable=False),
        sa.Column("purged_at", sa.String(), nullable=True),
        sa.Column("purged_reason", sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(
            ["tenant_id", "evaluation_grant_id"],
            ["purpose_consent_grants.tenant_id", "purpose_consent_grants.grant_id"],
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "retention_grant_id"],
            ["purpose_consent_grants.tenant_id", "purpose_consent_grants.grant_id"],
        ),
        sa.PrimaryKeyConstraint("tenant_id", "evidence_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "citedesk_evidence" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "citedesk_evidence" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "citedesk_evidence" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            """CREATE FUNCTION protect_citedesk_evidence() RETURNS trigger AS $$
            BEGIN
              IF TG_OP = 'UPDATE'
                 AND OLD.payload_ciphertext IS NOT NULL
                 AND NEW.payload_ciphertext IS NULL
                 AND NEW.purged_at IS NOT NULL
                 AND NEW.purged_reason IS NOT NULL
                 AND ROW(NEW.tenant_id, NEW.evidence_id, NEW.schema_version,
                         NEW.source_ref, NEW.source_family_id, NEW.source_sha256,
                         NEW.receipt_sha256, NEW.evaluation_grant_id,
                         NEW.retention_grant_id, NEW.created_at, NEW.retention_until)
                     IS NOT DISTINCT FROM
                     ROW(OLD.tenant_id, OLD.evidence_id, OLD.schema_version,
                         OLD.source_ref, OLD.source_family_id, OLD.source_sha256,
                         OLD.receipt_sha256, OLD.evaluation_grant_id,
                         OLD.retention_grant_id, OLD.created_at, OLD.retention_until)
              THEN RETURN NEW;
              END IF;
              RAISE EXCEPTION 'CiteDesk evidence is immutable except for artifact purge';
            END; $$ LANGUAGE plpgsql"""
        )
        op.execute(
            'CREATE TRIGGER "citedesk_evidence_immutable" '
            'BEFORE UPDATE OR DELETE ON "citedesk_evidence" '
            "FOR EACH ROW EXECUTE FUNCTION protect_citedesk_evidence()"
        )
    else:
        op.execute(
            '''CREATE TRIGGER "citedesk_evidence_immutable_update"
            BEFORE UPDATE ON "citedesk_evidence"
            WHEN NOT (
              OLD.payload_ciphertext IS NOT NULL AND NEW.payload_ciphertext IS NULL
              AND NEW.purged_at IS NOT NULL AND NEW.purged_reason IS NOT NULL
              AND NEW.tenant_id IS OLD.tenant_id
              AND NEW.evidence_id IS OLD.evidence_id
              AND NEW.schema_version IS OLD.schema_version
              AND NEW.source_ref IS OLD.source_ref
              AND NEW.source_family_id IS OLD.source_family_id
              AND NEW.source_sha256 IS OLD.source_sha256
              AND NEW.receipt_sha256 IS OLD.receipt_sha256
              AND NEW.evaluation_grant_id IS OLD.evaluation_grant_id
              AND NEW.retention_grant_id IS OLD.retention_grant_id
              AND NEW.created_at IS OLD.created_at
              AND NEW.retention_until IS OLD.retention_until
            )
            BEGIN SELECT RAISE(ABORT, 'CiteDesk evidence is immutable except for artifact purge'); END'''
        )
        op.execute(
            '''CREATE TRIGGER "citedesk_evidence_immutable_delete"
            BEFORE DELETE ON "citedesk_evidence"
            BEGIN SELECT RAISE(ABORT, 'CiteDesk evidence tombstones cannot be deleted'); END'''
        )


def downgrade() -> None:
    dialect = op.get_bind().dialect.name
    if dialect == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "citedesk_evidence_immutable" ON "citedesk_evidence"'
        )
        op.execute("DROP FUNCTION IF EXISTS protect_citedesk_evidence()")
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "citedesk_evidence"')
    else:
        op.execute('DROP TRIGGER IF EXISTS "citedesk_evidence_immutable_update"')
        op.execute('DROP TRIGGER IF EXISTS "citedesk_evidence_immutable_delete"')
    op.drop_table("citedesk_evidence")

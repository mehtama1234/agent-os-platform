"""Bind CiteDesk evidence grants to the complete persisted operation."""

from alembic import op
import sqlalchemy as sa


revision = "c91e8a4b2d73"
down_revision = "7e1c4b9a2d60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "citedesk_evidence",
        sa.Column("authorization_sha256", sa.String(length=64), nullable=True),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            """CREATE OR REPLACE FUNCTION protect_citedesk_evidence() RETURNS trigger AS $$
            BEGIN
              IF TG_OP = 'UPDATE'
                 AND OLD.payload_ciphertext IS NOT NULL
                 AND NEW.payload_ciphertext IS NULL
                 AND NEW.purged_at IS NOT NULL
                 AND NEW.purged_reason IS NOT NULL
                 AND ROW(NEW.tenant_id, NEW.evidence_id, NEW.schema_version,
                         NEW.source_ref, NEW.source_family_id, NEW.source_sha256,
                         NEW.authorization_sha256, NEW.receipt_sha256,
                         NEW.evaluation_grant_id, NEW.retention_grant_id,
                         NEW.created_at, NEW.retention_until)
                     IS NOT DISTINCT FROM
                     ROW(OLD.tenant_id, OLD.evidence_id, OLD.schema_version,
                         OLD.source_ref, OLD.source_family_id, OLD.source_sha256,
                         OLD.authorization_sha256, OLD.receipt_sha256,
                         OLD.evaluation_grant_id, OLD.retention_grant_id,
                         OLD.created_at, OLD.retention_until)
              THEN RETURN NEW;
              END IF;
              RAISE EXCEPTION 'CiteDesk evidence is immutable except for artifact purge';
            END; $$ LANGUAGE plpgsql"""
        )
    else:
        op.execute('DROP TRIGGER IF EXISTS "citedesk_evidence_immutable_update"')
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
              AND NEW.authorization_sha256 IS OLD.authorization_sha256
              AND NEW.receipt_sha256 IS OLD.receipt_sha256
              AND NEW.evaluation_grant_id IS OLD.evaluation_grant_id
              AND NEW.retention_grant_id IS OLD.retention_grant_id
              AND NEW.created_at IS OLD.created_at
              AND NEW.retention_until IS OLD.retention_until
            )
            BEGIN SELECT RAISE(ABORT, 'CiteDesk evidence is immutable except for artifact purge'); END'''
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            """CREATE OR REPLACE FUNCTION protect_citedesk_evidence() RETURNS trigger AS $$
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
    else:
        op.execute('DROP TRIGGER IF EXISTS "citedesk_evidence_immutable_update"')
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
    op.drop_column("citedesk_evidence", "authorization_sha256")

"""Retain VaultOps replay identity after purging terminal intent payloads."""

from alembic import op
import sqlalchemy as sa


revision = "f01d9a7c2e46"
down_revision = "c0f071a22b33"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "vaultops_intent_tombstones",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("intent_id", sa.String(), nullable=False),
        sa.Column("idempotency_key", sa.String(), nullable=False),
        sa.Column("claim_key", sa.String(), nullable=False),
        sa.Column("payload_sha256", sa.String(length=64), nullable=False),
        sa.Column("purged_at", sa.String(length=40), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "intent_id"),
        sa.UniqueConstraint("tenant_id", "idempotency_key"),
        sa.UniqueConstraint("tenant_id", "claim_key"),
    )
    if op.get_bind().dialect.name != "postgresql":
        return
    op.execute('ALTER TABLE "vaultops_intent_tombstones" ENABLE ROW LEVEL SECURITY')
    op.execute('ALTER TABLE "vaultops_intent_tombstones" FORCE ROW LEVEL SECURITY')
    op.execute(
        'CREATE POLICY tenant_isolation ON "vaultops_intent_tombstones" '
        "USING (tenant_id = current_setting('app.tenant_id', true)) "
        "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
    )
    op.execute(
        """CREATE FUNCTION lock_vaultops_intent_identity(tid text, claim text, idem text)
        RETURNS void LANGUAGE plpgsql AS $$
        DECLARE first_lock bigint; second_lock bigint;
        BEGIN
            first_lock := hashtextextended(tid || ':' || length(claim)::text || ':' || claim, 0);
            second_lock := hashtextextended(tid || ':' || length(idem)::text || ':' || idem, 0);
            IF first_lock = second_lock THEN
                PERFORM pg_advisory_xact_lock(first_lock);
            ELSIF first_lock < second_lock THEN
                PERFORM pg_advisory_xact_lock(first_lock);
                PERFORM pg_advisory_xact_lock(second_lock);
            ELSE
                PERFORM pg_advisory_xact_lock(second_lock);
                PERFORM pg_advisory_xact_lock(first_lock);
            END IF;
        END $$"""
    )
    op.execute(
        """CREATE FUNCTION guard_vaultops_intent_reuse() RETURNS trigger AS $$
        BEGIN
            PERFORM lock_vaultops_intent_identity(NEW.tenant_id, NEW.claim_key, NEW.idempotency_key);
            IF EXISTS (
                SELECT 1 FROM vaultops_intent_tombstones t
                WHERE t.tenant_id = NEW.tenant_id
                  AND (t.claim_key = NEW.claim_key OR t.idempotency_key = NEW.idempotency_key)
            ) THEN
                RAISE EXCEPTION 'VaultOps intent identity has a retained no-replay tombstone';
            END IF;
            RETURN NEW;
        END $$ LANGUAGE plpgsql"""
    )
    op.execute(
        'CREATE TRIGGER "vaultops_intents_no_replay_after_purge" '
        'BEFORE INSERT ON "vaultops_intents" FOR EACH ROW '
        'EXECUTE FUNCTION guard_vaultops_intent_reuse()'
    )
    op.execute(
        """CREATE FUNCTION reject_vaultops_intent_tombstone_mutation() RETURNS trigger AS $$
        BEGIN RAISE EXCEPTION 'VaultOps intent tombstones are immutable'; END $$ LANGUAGE plpgsql"""
    )
    op.execute(
        'CREATE TRIGGER "vaultops_intent_tombstones_immutable" '
        'BEFORE UPDATE OR DELETE ON "vaultops_intent_tombstones" '
        'FOR EACH ROW EXECUTE FUNCTION reject_vaultops_intent_tombstone_mutation()'
    )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP TRIGGER IF EXISTS "vaultops_intents_no_replay_after_purge" ON "vaultops_intents"')
        op.execute('DROP TRIGGER IF EXISTS "vaultops_intent_tombstones_immutable" ON "vaultops_intent_tombstones"')
        op.execute("DROP FUNCTION IF EXISTS guard_vaultops_intent_reuse()")
        op.execute("DROP FUNCTION IF EXISTS reject_vaultops_intent_tombstone_mutation()")
        op.execute("DROP FUNCTION IF EXISTS lock_vaultops_intent_identity(text, text, text)")
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "vaultops_intent_tombstones"')
    op.drop_table("vaultops_intent_tombstones")

"""Add revocation and retention tombstones for Closed-Loop outcome evidence."""

from alembic import op
import sqlalchemy as sa


revision = "b71c5d92a406"
down_revision = "8a17c2d9e610"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "closed_loop_intent_outcome_event_tombstones",
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("event_id", sa.String(length=64), nullable=False),
        sa.Column("payload_sha256", sa.String(length=64), nullable=False),
        sa.Column("purge_reason", sa.String(length=32), nullable=False),
        sa.Column("retention_days", sa.Integer(), nullable=True),
        sa.Column("purged_at", sa.String(length=40), nullable=False),
        sa.CheckConstraint(
            "purge_reason IN ('retention_expired', 'grant_revoked')",
            name="ck_closed_loop_outcome_tombstone_reason",
        ),
        sa.CheckConstraint(
            "length(payload_sha256) = 64 AND "
            "((purge_reason = 'retention_expired' AND retention_days BETWEEN 1 AND 36500) OR "
            "(purge_reason = 'grant_revoked' AND retention_days IS NULL))",
            name="ck_closed_loop_outcome_tombstone_shape",
        ),
        sa.PrimaryKeyConstraint("tenant_id", "event_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        table = "closed_loop_intent_outcome_event_tombstones"
        op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
        op.execute(
            f'CREATE POLICY tenant_isolation ON "{table}" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            'DROP TRIGGER "closed_loop_intent_outcome_events_immutable" '
            'ON "closed_loop_intent_outcome_events"'
        )
        op.execute(
            '''CREATE TRIGGER "closed_loop_intent_outcome_events_immutable_update"
            BEFORE UPDATE ON "closed_loop_intent_outcome_events"
            FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()'''
        )
        op.execute(
            '''CREATE FUNCTION guard_closed_loop_outcome_evidence_delete() RETURNS trigger AS $$
            DECLARE
                tomb RECORD;
                event_cycle_id text;
                intent RECORD;
                authorization_withdrawn boolean := false;
            BEGIN
                SELECT * INTO tomb FROM closed_loop_intent_outcome_event_tombstones
                WHERE tenant_id = OLD.tenant_id AND event_id = OLD.event_id;
                IF NOT FOUND THEN
                    RAISE EXCEPTION 'Closed-Loop outcome event tombstone is required';
                END IF;
                IF tomb.purge_reason = 'retention_expired' THEN
                    IF tomb.retention_days IS NULL OR tomb.retention_days < 1 OR
                       tomb.retention_days > 36500 OR
                       tomb.purged_at::timestamptz > statement_timestamp() OR
                       OLD.recorded_at::timestamptz >
                         tomb.purged_at::timestamptz - make_interval(days => tomb.retention_days) THEN
                        RAISE EXCEPTION 'Closed-Loop outcome event retention has not elapsed';
                    END IF;
                ELSIF tomb.purge_reason = 'grant_revoked' THEN
                    event_cycle_id := OLD.cycle_id;
                    IF event_cycle_id IS NULL THEN
                        SELECT cycle_id INTO event_cycle_id
                        FROM closed_loop_intent_outcome_events
                        WHERE tenant_id = OLD.tenant_id AND event_id = OLD.submission_id;
                    END IF;
                    SELECT source_family_id, grant_bindings_json INTO intent
                    FROM closed_loop_execution_intents
                    WHERE tenant_id = OLD.tenant_id AND cycle_id = event_cycle_id;
                    IF NOT FOUND THEN
                        RAISE EXCEPTION 'Closed-Loop outcome event intent is missing';
                    END IF;
                    SELECT EXISTS (
                        SELECT 1 FROM source_family_withdrawals w
                        WHERE w.tenant_id = OLD.tenant_id
                          AND w.source_family_id = intent.source_family_id
                    ) OR EXISTS (
                        SELECT 1
                        FROM jsonb_array_elements(intent.grant_bindings_json::jsonb) AS b(value)
                        CROSS JOIN LATERAL jsonb_array_elements_text(b.value->'grant_ids') AS g(grant_id)
                        WHERE EXISTS (
                            SELECT 1 FROM purpose_consent_withdrawals w
                            WHERE w.tenant_id = OLD.tenant_id AND w.grant_id = g.grant_id
                        ) OR EXISTS (
                            SELECT 1 FROM purpose_consent_grants p
                            WHERE p.tenant_id = OLD.tenant_id AND p.grant_id = g.grant_id
                              AND p.expires_at::timestamptz <= statement_timestamp()
                        )
                    ) INTO authorization_withdrawn;
                    IF NOT authorization_withdrawn THEN
                        RAISE EXCEPTION 'Closed-Loop outcome event authority remains active';
                    END IF;
                ELSE
                    RAISE EXCEPTION 'unsupported Closed-Loop outcome purge reason';
                END IF;
                RETURN OLD;
            END;
            $$ LANGUAGE plpgsql'''
        )
        op.execute(
            '''CREATE TRIGGER "closed_loop_intent_outcome_events_retention_delete"
            BEFORE DELETE ON "closed_loop_intent_outcome_events"
            FOR EACH ROW EXECUTE FUNCTION guard_closed_loop_outcome_evidence_delete()'''
        )
        op.execute(
            '''CREATE FUNCTION guard_closed_loop_outcome_event_id_reuse() RETURNS trigger AS $$
            BEGIN
                IF EXISTS (SELECT 1 FROM closed_loop_intent_outcome_event_tombstones t
                           WHERE t.tenant_id = NEW.tenant_id AND t.event_id = NEW.event_id) THEN
                    RAISE EXCEPTION 'Closed-Loop outcome event ID is tombstoned';
                END IF;
                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql'''
        )
        op.execute(
            '''CREATE TRIGGER "closed_loop_intent_outcome_events_no_reuse"
            BEFORE INSERT ON "closed_loop_intent_outcome_events"
            FOR EACH ROW EXECUTE FUNCTION guard_closed_loop_outcome_event_id_reuse()'''
        )
        op.execute(
            '''CREATE TRIGGER "closed_loop_intent_outcome_event_tombstones_immutable"
            BEFORE UPDATE OR DELETE ON "closed_loop_intent_outcome_event_tombstones"
            FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()'''
        )
    else:
        for action in ("UPDATE", "DELETE"):
            op.execute(
                f'DROP TRIGGER IF EXISTS "closed_loop_intent_outcome_events_immutable_{action.lower()}"'
            )
        op.execute(
            '''CREATE TRIGGER "closed_loop_intent_outcome_events_immutable_update"
            BEFORE UPDATE ON "closed_loop_intent_outcome_events"
            BEGIN SELECT RAISE(ABORT, 'Closed-Loop outcome evidence is immutable'); END'''
        )
        op.execute(
            '''CREATE TRIGGER "closed_loop_intent_outcome_events_no_reuse"
            BEFORE INSERT ON "closed_loop_intent_outcome_events"
            WHEN EXISTS (SELECT 1 FROM closed_loop_intent_outcome_event_tombstones t
                         WHERE t.tenant_id = NEW.tenant_id AND t.event_id = NEW.event_id)
            BEGIN SELECT RAISE(ABORT, 'Closed-Loop outcome event ID is tombstoned'); END'''
        )
        op.execute(
            '''CREATE TRIGGER "closed_loop_intent_outcome_events_retention_delete"
            BEFORE DELETE ON "closed_loop_intent_outcome_events"
            WHEN NOT EXISTS (
                SELECT 1 FROM closed_loop_intent_outcome_event_tombstones t
                WHERE t.tenant_id = OLD.tenant_id AND t.event_id = OLD.event_id
                  AND ((t.purge_reason = 'retention_expired' AND t.retention_days BETWEEN 1 AND 36500
                        AND julianday(t.purged_at) <= julianday('now')
                        AND julianday(OLD.recorded_at) <= julianday(t.purged_at) - t.retention_days)
                    OR t.purge_reason = 'grant_revoked')
            )
            BEGIN SELECT RAISE(ABORT, 'Closed-Loop outcome event tombstone or eligibility is required'); END'''
        )
        for action in ("UPDATE", "DELETE"):
            op.execute(
                f'''CREATE TRIGGER "closed_loop_intent_outcome_event_tombstones_immutable_{action.lower()}"
                BEFORE {action} ON "closed_loop_intent_outcome_event_tombstones"
                BEGIN SELECT RAISE(ABORT, 'Closed-Loop outcome tombstones are immutable'); END'''
            )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "closed_loop_intent_outcome_events_retention_delete" '
            'ON "closed_loop_intent_outcome_events"'
        )
        op.execute(
            'DROP TRIGGER IF EXISTS "closed_loop_intent_outcome_events_no_reuse" '
            'ON "closed_loop_intent_outcome_events"'
        )
        op.execute(
            'DROP TRIGGER IF EXISTS "closed_loop_intent_outcome_events_immutable_update" '
            'ON "closed_loop_intent_outcome_events"'
        )
        op.execute(
            'DROP TRIGGER IF EXISTS "closed_loop_intent_outcome_event_tombstones_immutable" '
            'ON "closed_loop_intent_outcome_event_tombstones"'
        )
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "closed_loop_intent_outcome_event_tombstones"')
        op.execute("DROP FUNCTION IF EXISTS guard_closed_loop_outcome_event_id_reuse()")
        op.execute("DROP FUNCTION IF EXISTS guard_closed_loop_outcome_evidence_delete()")
        op.execute(
            '''CREATE TRIGGER "closed_loop_intent_outcome_events_immutable"
            BEFORE UPDATE OR DELETE ON "closed_loop_intent_outcome_events"
            FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()'''
        )
    else:
        for trigger in (
            "closed_loop_intent_outcome_events_immutable_update",
            "closed_loop_intent_outcome_events_no_reuse",
            "closed_loop_intent_outcome_events_retention_delete",
            "closed_loop_intent_outcome_event_tombstones_immutable_update",
            "closed_loop_intent_outcome_event_tombstones_immutable_delete",
        ):
            op.execute(f'DROP TRIGGER IF EXISTS "{trigger}"')
        op.execute(
            '''CREATE TRIGGER "closed_loop_intent_outcome_events_immutable_delete"
            BEFORE DELETE ON "closed_loop_intent_outcome_events"
            BEGIN SELECT RAISE(ABORT, 'Closed-Loop outcome evidence is immutable'); END'''
        )
    op.drop_table("closed_loop_intent_outcome_event_tombstones")

# ADR-028: Tenant SLO Alert Delivery

- **Status:** Accepted (repo-only delivery mechanism)
- **Date:** 2026-12-05
- **Related:** ADR-027

## Context

The API already records tenant-scoped request aggregates and evaluates thresholds
chosen by each pilot owner. The SLO endpoint exposed a state, but it did not notify
any receiver. That left threshold configuration without a delivery path or retry
evidence.

## Decision

Add optional `PILOT_SLO_ALERT_WEBHOOKS` configuration by tenant. Each configured
tenant must also have `PILOT_SLO_THRESHOLDS`. Destinations must use HTTPS and
secrets must be 32–512 characters; URLs cannot embed credentials, query values,
or fragments. Threshold values remain tenant-approved and have no invented
defaults.

In staging and production, a background worker checks configured tenants every
minute and writes state transitions to a tenant-RLS-protected outbox. It emits
firing and resolved transitions, sends canonical JSON signed with HMAC-SHA256,
and includes an idempotency key. The payload contains only tenant ID, alert
state, observation time, and bounded violation values. It excludes request
paths, customer content, credentials, and provider response bodies. Delivery
uses a 5-second timeout, retries from 15 seconds up to one hour, records only
the HTTP status or exception type, and removes delivered events after 30 days.
Unresolved events remain queued for retry and operator review. The SLO endpoint
exposes configured state, pending count, last delivery status, and sanitized
error code.

## Operational boundary

Webhook delivery is at least once. The receiver must verify the signature and
deduplicate by idempotency key. A successful HTTP response does not establish
human acknowledgement or a staffed on-call rotation. Before enabling a tenant,
an owner must approve the receiver, name primary and backup responders, rehearse
firing/resolution/retry and stop controls, and retain the evidence in the
protected operations record. No hosted receiver or on-call exercise is claimed
by this ADR.

## Acceptance

Unit tests cover HTTPS/secret/tenant validation, firing and resolved delivery,
HMAC signing, idempotency, retry after a transient 503, payload minimization,
and 30-day delivered-event cleanup. The PostgreSQL integration fixture verifies
forced RLS on alert state and outbox rows. Hosted delivery and human escalation
remain account-owner evidence gates.

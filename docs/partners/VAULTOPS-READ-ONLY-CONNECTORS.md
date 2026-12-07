# VaultOps read-only Zendesk and Stripe connectors

`python -m scripts.connect_vaultops_sources` fetches a bounded Zendesk ticket cursor
export and a bounded Stripe refund list, then writes one minimized VaultOps snapshot
and digest-only import manifest. Both adapters issue only HTTPS `GET` requests.
They do not create/update tickets, create refunds, or write to either source system.

The API user and Stripe key must be separately provisioned with read-only permissions.
Use a Zendesk API token attached to a user with ticket-read access and a Stripe
restricted key scoped only to the required refund-read operation. The code checks
the restricted-key prefix and uses GET-only methods; it cannot verify how an account
owner configured either provider's permissions. Credentials are read from the
operator process environment, are never placed in the bundle, and must not be passed
to an agent or sandbox.

## Field mapping and data minimization

Zendesk fields must be configured explicitly by numeric custom-field ID. The
connector reads charge and optional claim references, promise classification,
minor-unit amount, currency, ticket status, and update time. Unknown promise values
become `unclear`; narratives, subject, requester, email, comments, and all other
fields are discarded. Solved/closed tickets become `closed`; the other supported
ticket statuses become `open`.

Stripe reads refunds within `created[gte]` and `created[lte]`. It preserves refund
status and minor-unit amount, and maps the refund's creation timestamp into the
VaultOps refund time field. Optional Stripe metadata can supply the same claim
reference mapped from Zendesk. Unknown refund states fail the whole import; they are
never guessed to be successful.

Provider ticket, charge, refund, claim, and merchant identifiers are replaced by
tenant-scoped HMAC pseudonyms before output. Use the same 32-byte-or-longer
`VAULTOPS_IDENTIFIER_HMAC_KEY` for both adapters. Changing that key prevents joins
with earlier exports. The key is an operator secret and is never embedded in the
bundle. Identifiers are pseudonymous metadata and still require the partner's
approved handling controls.

The APIs return current provider records across paginated requests, not a
transactionally frozen point-in-time snapshot. Stripe refund `created` time is not
the same as the time its status last changed. The import manifest binds exactly the
normalized bytes fetched; it does not prove provider completeness, event-history
coverage, partner authority, or finance truth. The operator must verify source
counts, export freshness, cohort criteria, grant scope, and adjudication protocol
before enrolling a study. Use Zendesk's [cursor-based incremental ticket export](https://developer.zendesk.com/api-reference/ticketing/ticket-management/incremental_exports/)
and Stripe's [refund list API](https://docs.stripe.com/api/refunds/list) as the
underlying read paths.

## Operator invocation

Provision these values in a secret manager or short-lived protected process
environment; never put them in command-line arguments or repository files:

- `ZENDESK_EMAIL`, `ZENDESK_API_TOKEN`
- `STRIPE_RESTRICTED_READ_KEY` (operator-scoped for refund reads)
- `VAULTOPS_TENANT_ID`, `VAULTOPS_MERCHANT_KEY`
- `VAULTOPS_IDENTIFIER_HMAC_KEY` (URL-safe base64 for at least 32 bytes)

Example:

```sh
python -m scripts.connect_vaultops_sources \
  --zendesk-subdomain example \
  --ticket-start 2026-11-01T00:00:00Z \
  --refund-start 2026-11-01T00:00:00Z \
  --refund-end 2026-12-01T00:00:00Z \
  --charge-field-id 123456 \
  --promise-field-id 234567 \
  --claim-field-id 345678 \
  --amount-field-id 456789 \
  --currency-field-id 567890 \
  --claim-metadata-key claim_id \
  --output /secure-operations/partner-one-study.json
```

The command requires an output path outside the repository, creates it exclusively
with mode `0600`, bounds each export to 5,000 rows and 100 pages, rejects pagination
host changes and duplicate/malformed records, and emits no provider response body
on errors. A complete command run is not a hosted deployment or a consent grant.
Keep staging and production data routes disabled until the account owner has
rehearsed grants, retention, withdrawal, deletion, restore, and incident response.

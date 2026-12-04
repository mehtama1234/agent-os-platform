# VaultOps read-only CSV import

`python3 -m scripts.import_vaultops_exports` normalizes two UTF-8 CSV files into the `ShadowInput` JSON accepted by the VaultOps study API. It writes the normalized payload to stdout and never stores either file. Use protected local storage for source exports and choose an explicit protected destination for the JSON output.

This is a normalized partner import contract, not a Zendesk, Intercom, or Stripe API connector. A partner export must first be mapped into the columns below. The adapter validates tenant, identifiers, timestamps, amounts, currency, status, and cross-export timing; it does not establish that the source export is authentic or complete.

The importer always replaces ticket `summary` text with an empty string before emitting the normalized payload. Do not rely on automatic redaction for names, payment data, or arbitrary text in identifiers: map claim, ticket, merchant, charge, and refund identifiers to partner-approved opaque values before export. Keep the source export in approved protected storage; the adapter emits a minimized, narrative-free payload and performs no source-system writes.

Use `--manifest-out` when preparing purpose grants. The optional mode-0600 file contains the normalized whole-snapshot digest and a SHA-256 digest for each normalized ticket/billing export alongside its opaque `source_ref`. Those digests use the same canonicalization as VaultOps study fingerprints, so grantors can bind `evaluation` and `retention` records to the exact imported payload. The manifest has no source rows or ticket summary text. It is created exclusively and refuses to overwrite an existing file; keep it in protected storage because source references and digests are still study metadata.

## Ticket CSV columns

Required header, with one current row per ticket:

`claim_id,ticket_id,merchant_id,charge_id,updated_at,status,promise,amount_minor,currency,summary`

Allowed `status`: `open`, `closed`. Allowed `promise`: `refund`, `customer_receipt`, `unclear`. `claim_id`, `charge_id`, and `amount_minor` may be empty. `updated_at` must include a timezone. `amount_minor` is an integer in the currency's minor unit.

## Refund CSV columns

Required header, with one current row per refund:

`claim_id,refund_id,merchant_id,charge_id,updated_at,status,amount_minor,currency`

Allowed `status`: `accepted`, `pending`, `succeeded`, `failed`, `canceled`. `claim_id` may be empty. `updated_at` must include a timezone. `amount_minor` is a positive integer in the currency's minor unit.

Each file is limited to 16 MiB and 5,000 records. CSV headers must match exactly. Invalid rows produce a generic validation error without echoing row contents.

One VaultOps study can enroll at most 128 reconciled cases. For larger consecutive windows, split the source exports into non-overlapping consecutive cohorts, assign each a distinct study ID and cohort reference, and preserve a record of the split before adjudication. Do not select a favorable subset after seeing routing outcomes.

## Example

```sh
python3 -m scripts.import_vaultops_exports \
  --tickets-csv /secure-input/tickets.csv \
  --billing-csv /secure-input/refunds.csv \
  --tenant-id partner-one \
  --tickets-source zendesk-export-2026-12-01 \
  --tickets-exported-at 2026-12-02T00:00:00Z \
  --billing-source stripe-export-2026-12-01 \
  --billing-exported-at 2026-12-02T00:00:00Z \
  --manifest-out /secure-output/import-manifest.json \
  > /secure-output/shadow-input.json
```

Review the output destination and file permissions before use. Do not commit exports, normalized payloads, credentials, or customer content to the repository. A real study still requires lawful export authority, consecutive sampling, an independent finance adjudicator, retention, and deletion terms.

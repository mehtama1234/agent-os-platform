# VaultOps read-only CSV import

`python3 -m scripts.import_vaultops_exports` normalizes two UTF-8 CSV files into the `ShadowInput` JSON accepted by the VaultOps study API. It writes the normalized payload to stdout and never stores either file. Use protected local storage for source exports and choose an explicit protected destination for the JSON output.

This is a normalized partner import contract, not a Zendesk, Intercom, or Stripe API connector. A partner export must first be mapped into the columns below. The adapter validates tenant, identifiers, timestamps, amounts, currency, status, and cross-export timing; it does not establish that the source export is authentic or complete.

## Ticket CSV columns

Required header, with one current row per ticket:

`claim_id,ticket_id,merchant_id,charge_id,updated_at,status,promise,amount_minor,currency,summary`

Allowed `status`: `open`, `closed`. Allowed `promise`: `refund`, `customer_receipt`, `unclear`. `claim_id`, `charge_id`, and `amount_minor` may be empty. `updated_at` must include a timezone. `amount_minor` is an integer in the currency's minor unit.

## Refund CSV columns

Required header, with one current row per refund:

`claim_id,refund_id,merchant_id,charge_id,updated_at,status,amount_minor,currency`

Allowed `status`: `accepted`, `pending`, `succeeded`, `failed`, `canceled`. `claim_id` may be empty. `updated_at` must include a timezone. `amount_minor` is a positive integer in the currency's minor unit.

Each file is limited to 16 MiB and 5,000 records. CSV headers must match exactly. Invalid rows produce a generic validation error without echoing row contents.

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
  > /secure-output/shadow-input.json
```

Review the output destination and file permissions before use. Do not commit exports, normalized payloads, credentials, or customer content to the repository. A real study still requires lawful export authority, consecutive sampling, an independent finance adjudicator, retention, and deletion terms.

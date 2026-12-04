"""Normalize read-only ticket and refund CSV exports for VaultOps studies.

The command emits one validated ShadowInput JSON document to stdout. It does not
persist raw exports; callers should use protected storage and access controls.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from packages.products.vaultops.shadow import Billing, ShadowInput, Ticket, Tickets, Refund

MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_RECORDS = 5000


def _read_rows(path: Path, model, integer_fields: set[str]) -> list[dict[str, Any]]:
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            raise ValueError("export exceeds the 16 MiB file limit")
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            fields = reader.fieldnames
            expected = set(model.model_fields)
            if not fields or len(fields) != len(set(fields)) or set(fields) != expected:
                raise ValueError("CSV headers do not match the normalized export contract")
            rows = []
            for index, row in enumerate(reader, start=2):
                if index > MAX_RECORDS + 1:
                    raise ValueError("export exceeds the 5,000 record limit")
                if None in row:
                    raise ValueError("CSV row has more cells than headers")
                for field in ("claim_id", "charge_id"):
                    if field in row and row[field] == "":
                        row[field] = None
                if "amount_minor" in row:
                    raw_amount = row["amount_minor"]
                    if raw_amount == "":
                        row["amount_minor"] = None
                    else:
                        try:
                            row["amount_minor"] = int(raw_amount)
                        except (TypeError, ValueError) as exc:
                            raise ValueError("CSV contains an invalid integer field") from exc
                for field in integer_fields:
                    try:
                        row[field] = int(row[field])
                    except (KeyError, TypeError, ValueError) as exc:
                        raise ValueError("CSV contains an invalid integer field") from exc
                rows.append(row)
            return rows
    except OSError as exc:
        raise ValueError("Unable to read the supplied export file") from exc


def normalize_exports(
    *,
    tickets_path: Path,
    billing_path: Path,
    tenant_id: str,
    tickets_source: str,
    tickets_exported_at: str,
    billing_source: str,
    billing_exported_at: str,
) -> dict[str, Any]:
    try:
        tickets = Tickets(
            tenant_id=tenant_id,
            source=tickets_source,
            exported_at=tickets_exported_at,
            records=[Ticket.model_validate(row) for row in _read_rows(tickets_path, Ticket, set())],
        )
        billing = Billing(
            tenant_id=tenant_id,
            source=billing_source,
            exported_at=billing_exported_at,
            records=[
                Refund.model_validate(row)
                for row in _read_rows(billing_path, Refund, {"amount_minor"})
            ],
        )
        return ShadowInput(tickets=tickets, billing=billing).model_dump(mode="json")
    except ValidationError:
        raise ValueError("Export data does not match the VaultOps snapshot contract") from None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tickets-csv", required=True, type=Path)
    parser.add_argument("--billing-csv", required=True, type=Path)
    parser.add_argument("--tenant-id", required=True)
    parser.add_argument("--tickets-source", required=True)
    parser.add_argument("--tickets-exported-at", required=True)
    parser.add_argument("--billing-source", required=True)
    parser.add_argument("--billing-exported-at", required=True)
    args = parser.parse_args()
    try:
        payload = normalize_exports(
            tickets_path=args.tickets_csv,
            billing_path=args.billing_csv,
            tenant_id=args.tenant_id,
            tickets_source=args.tickets_source,
            tickets_exported_at=args.tickets_exported_at,
            billing_source=args.billing_source,
            billing_exported_at=args.billing_exported_at,
        )
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(payload, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Normalize read-only ticket and refund CSV exports for VaultOps studies.

The command emits one validated ShadowInput JSON document to stdout. It does not
persist raw exports; callers should use protected storage and access controls.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from packages.products.vaultops.shadow import (
    Billing,
    Refund,
    ShadowInput,
    Ticket,
    Tickets,
    shadow_input_sha256,
    source_export_sha256,
)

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
        ticket_rows = _read_rows(tickets_path, Ticket, set())
        # Free-text support narratives can contain identifiers or sensitive details.
        # The read-only reconciliation only needs structured ticket fields.
        for row in ticket_rows:
            row["summary"] = ""
        tickets = Tickets(
            tenant_id=tenant_id,
            source=tickets_source,
            exported_at=tickets_exported_at,
            records=[Ticket.model_validate(row) for row in ticket_rows],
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


def import_manifest(payload: dict[str, Any]) -> dict[str, Any]:
    """Build digest-only source references from the normalized import payload."""
    try:
        snapshots = ShadowInput.model_validate(payload)
    except ValidationError:
        raise ValueError("Import manifest input does not match the VaultOps snapshot contract") from None
    return {
        "format": "vaultops-import-manifest/v1",
        "tenant_id": snapshots.tickets.tenant_id,
        "snapshot_sha256": shadow_input_sha256(snapshots),
        "source_exports": [
            {
                "kind": "tickets",
                "source_ref": snapshots.tickets.source,
                "source_sha256": source_export_sha256(snapshots.tickets),
            },
            {
                "kind": "billing",
                "source_ref": snapshots.billing.source,
                "source_sha256": source_export_sha256(snapshots.billing),
            },
        ],
    }


def write_private_manifest(path: Path, manifest: dict[str, Any]) -> None:
    """Create a mode-0600 manifest without overwriting an existing file."""
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(manifest, sort_keys=True, separators=(",", ":")))
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
    except Exception:
        path.unlink(missing_ok=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tickets-csv", required=True, type=Path)
    parser.add_argument("--billing-csv", required=True, type=Path)
    parser.add_argument("--tenant-id", required=True)
    parser.add_argument("--tickets-source", required=True)
    parser.add_argument("--tickets-exported-at", required=True)
    parser.add_argument("--billing-source", required=True)
    parser.add_argument("--billing-exported-at", required=True)
    parser.add_argument(
        "--manifest-out",
        type=Path,
        help="Optional protected path for the digest-only import manifest (created mode 0600, never overwritten)",
    )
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
    if args.manifest_out is not None:
        try:
            write_private_manifest(args.manifest_out, import_manifest(payload))
        except (OSError, ValueError) as exc:
            parser.error(f"Unable to create the import manifest: {type(exc).__name__}")
    print(json.dumps(payload, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

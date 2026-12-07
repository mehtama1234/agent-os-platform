"""Owner-run, tenant-scoped purge for expired purpose-use audit receipts.

Dry-run is the default. Pass --apply only after reviewing the candidate counts
and digest. The database writes an immutable minimized tombstone per deletion.
Dependent TITO training jobs hold deletion for review. A candidate-set change
during apply can leave earlier candidates purged; inspect the changed and
purged digests, rerun dry-run, and review remaining candidates before retrying.
"""

from __future__ import annotations

import argparse
import json
import os

from apps.api.purpose_consent import PurposeConsentLedger


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant-id", required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        parser.error("DATABASE_URL is required")
    ledger = PurposeConsentLedger(database_url)
    print(json.dumps(ledger.purge_expired_uses(args.tenant_id, apply=args.apply), sort_keys=True))


if __name__ == "__main__":
    main()

"""Create a synthetic migration review candidate without switching client files."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from taxora.return_migration import assert_source_unchanged, migrate_v1
from taxora.return_store import ReturnStore, StorageError


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Create a synthetic v2 migration review candidate, or compare its v1 source now. "
                    "This command does not switch the native interface or activate a client.")
    parser.add_argument("--source", type=Path, required=True, help="Existing synthetic v1 .taxora file")
    parser.add_argument("--destination", type=Path, required=True, help="Separate v2 .taxora candidate")
    parser.add_argument("--synthetic", action="store_true", required=True,
                        help="Explicitly confirm synthetic development data")
    parser.add_argument("--check-source", action="store_true",
                        help="Compare source with an existing candidate; create no new file")
    args = parser.parse_args(argv)
    try:
        store = ReturnStore(args.destination) if args.check_source else migrate_v1(
            args.source, args.destination)
        with store:
            check = assert_source_unchanged(store, args.source)
            report = {
                "status": "source_unchanged_at_check" if args.check_source else "review_candidate_created",
                "destination": str(store.path), "client_id": store.client["client_id"],
                "source_check": check,
                "returns": [
                    {"return_id": item["return_id"], "tax_year": item["identity"]["tax_year"],
                     "revision": item["revision"], "digest_scheme": item["digest_scheme"],
                     "identity_issues": item["identity_issues"]}
                    for item in store.list_returns()
                ],
            }
        print(json.dumps(report, indent=2))
        return 0
    except (StorageError, OSError, ValueError, sqlite3.Error) as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

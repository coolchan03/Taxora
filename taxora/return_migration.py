"""Exclusive v1 migration; no automatic file switching or financial transfer."""
from __future__ import annotations

from taxora.diagnostics import refuse

import sqlite3

from . import storage as v1
from .return_store import FINGERPRINT_SCHEME, _create_file, _fingerprint


class MigrationConflict(v1.StorageError):
    def __init__(self, expected_fingerprint, actual_fingerprint):
        self.expected_fingerprint = expected_fingerprint
        self.actual_fingerprint = actual_fingerprint
        super().__init__("The source client changed after the migration snapshot. "
                         "Reconcile the files before considering a cutover.")


def _capture_v1(source):
    """Read and validate all legacy rows within one read-only transaction."""
    path = v1._path(source)
    if not path.is_file():
        raise FileNotFoundError(path)
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=5.0,
                         isolation_level=None, autocommit=sqlite3.LEGACY_TRANSACTION_CONTROL)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        # Reuse the exact v1 validator without its writable file-open/configuration path.
        validator = object.__new__(v1.ClientStore)
        validator.path = path
        validator._db = db
        validator._validate()
        snapshot = {
            "client": [dict(row) for row in db.execute("SELECT * FROM client ORDER BY singleton")],
            "drafts": [dict(row) for row in db.execute("SELECT * FROM drafts ORDER BY tax_year")],
            "history": [dict(row) for row in db.execute(
                "SELECT * FROM draft_history ORDER BY tax_year,revision")],
        }
        db.execute("COMMIT")
        return snapshot
    except (ValueError, TypeError, KeyError, RecursionError) as error:
        raise v1.InvalidStoreError("Invalid source client snapshot.") from error
    except sqlite3.DatabaseError as error:
        code = getattr(error, "sqlite_errorcode", 0) & 0xFF
        if code in (sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB):
            raise v1.InvalidStoreError("Malformed source client file.") from error
        raise
    finally:
        if db.in_transaction:
            db.execute("ROLLBACK")
        db.close()


def migrate_v1(source, destination):
    """Create a separate synthetic v2 review candidate; preserve the original."""
    source_path = v1._path(source)
    target_path = v1._path(destination)
    if target_path.exists():
        raise FileExistsError(target_path)
    snapshot = _capture_v1(source_path)
    return _create_file(target_path, snapshot["client"][0], legacy_snapshot=snapshot)


def assert_source_unchanged(store, source):
    """Compare a fresh snapshot now; this never grants a durable cutover status."""
    row = store._ensure_open().execute(
        "SELECT fingerprint_scheme,source_fingerprint FROM migration_records WHERE singleton=1"
    ).fetchone()
    if row is None:
        raise refuse('Client file', 'Migration', "This return file has no v1 migration snapshot.", 'Correct the value named in the message, then try again.')
    if row["fingerprint_scheme"] != FINGERPRINT_SCHEME:
        raise v1.InvalidStoreError("Unsupported source fingerprint definition.")
    actual = _fingerprint(_capture_v1(source))
    if actual != row["source_fingerprint"]:
        raise MigrationConflict(row["source_fingerprint"], actual)
    return {
        "unchanged": True, "checked_at": v1._now(),
        "fingerprint_scheme": FINGERPRINT_SCHEME, "source_fingerprint": actual,
        "scope": "point-in-time comparison; no automatic cutover",
    }

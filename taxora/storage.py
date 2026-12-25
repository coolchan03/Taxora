"""Transactional single-file client storage (.taxora) for Taxora.

Amounts are exact decimal strings. This backend provides no encryption (planned for v1.1).
A client holding real taxpayer data must be created with synthetic=False and
acknowledge_unencrypted=True, which records that the owner accepted the unencrypted file.
Schema version 2 adds a persisted, hash-chained audit log; version 1 files are migrated on open.
"""
from __future__ import annotations

from taxora.diagnostics import refuse

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from uuid import UUID, uuid4

from taxora.audit_history import AuditLog, AuditEntry, AuditError, _digest as _audit_digest

APPLICATION_ID = 0x5441584F
SCHEMA_VERSION = 2

_SCHEMA_V1 = {
    "client": """CREATE TABLE client (
        singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
        client_id TEXT NOT NULL UNIQUE,
        client_number TEXT NOT NULL,
        client_code TEXT NOT NULL,
        display_name TEXT NOT NULL,
        entity_type TEXT NOT NULL,
        preparer TEXT NOT NULL DEFAULT '',
        reviewer TEXT NOT NULL DEFAULT '',
        synthetic INTEGER NOT NULL CHECK (synthetic = 1),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""",
    "drafts": """CREATE TABLE drafts (
        tax_year INTEGER PRIMARY KEY CHECK (tax_year >= 2010),
        revision INTEGER NOT NULL CHECK (revision > 0),
        data_json TEXT NOT NULL,
        digest TEXT NOT NULL CHECK (length(digest) = 64),
        saved_at TEXT NOT NULL
    )""",
    "draft_history": """CREATE TABLE draft_history (
        tax_year INTEGER NOT NULL REFERENCES drafts(tax_year),
        revision INTEGER NOT NULL CHECK (revision > 0),
        data_json TEXT NOT NULL,
        digest TEXT NOT NULL CHECK (length(digest) = 64),
        saved_at TEXT NOT NULL,
        PRIMARY KEY (tax_year, revision)
    )""",
}
_SCHEMA = {
    **_SCHEMA_V1,
    "client": _SCHEMA_V1["client"].replace("CHECK (synthetic = 1)", "CHECK (synthetic IN (0, 1))"),
    "audit_log": """CREATE TABLE audit_log (
        sequence INTEGER PRIMARY KEY CHECK (sequence > 0),
        actor TEXT NOT NULL,
        action TEXT NOT NULL,
        detail TEXT NOT NULL,
        previous_hash TEXT NOT NULL CHECK (length(previous_hash) = 64),
        entry_hash TEXT NOT NULL CHECK (length(entry_hash) = 64),
        at TEXT NOT NULL
    )""",
}
_EDITABLE = frozenset({"client_code", "display_name", "preparer", "reviewer"})
_CREDENTIAL_KEYS = frozenset({
    "password", "passwd", "apikey", "accesstoken", "refreshtoken",
    "clientsecret", "privatekey", "credentials",
})
_NAME_FIELDS = {
    key: None for key in ("name", "first_name", "middle_name", "last_name", "suffix",
                         "preferred_name", "taxpayer_name", "spouse_name",
                         "legal_name", "business_name", "entity_name", "dba")
}
_ADDRESS_FIELDS = {
    key: None for key in ("line1", "line2", "street", "street2", "city", "state",
                         "postal_code", "zip", "country")
}
_CONTACT_FIELDS = {key: None for key in ("email", "phone", "mobile", "fax")}
_IDENTITY_FIELDS = {
    **_NAME_FIELDS, **_CONTACT_FIELDS,
    "entity_type": None, "address_line1": None, "address_line2": None,
    "city": None, "state": None, "postal_code": None, "country": None,
    "address": _ADDRESS_FIELDS, "contact": _CONTACT_FIELDS,
    "taxpayer": _NAME_FIELDS, "spouse": _NAME_FIELDS,
}


class StorageError(RuntimeError):
    """The store cannot perform the requested operation."""


class InvalidStoreError(StorageError):
    """The file is malformed, unsupported, or internally inconsistent."""


class VersionConflict(StorageError):
    """A save is based on an obsolete revision."""

    def __init__(self, tax_year: int, expected_revision: int, actual_revision: int):
        self.tax_year = tax_year
        self.expected_revision = expected_revision
        self.actual_revision = actual_revision
        super().__init__(
            f"Tax year {tax_year} is at revision {actual_revision}; "
            f"expected {expected_revision}. Reload before saving."
        )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _path(value) -> Path:
    path = Path(value).expanduser().resolve()
    if path.suffix.lower() != ".taxora":
        raise refuse('Client file', 'File name', "Client files must use the .taxora extension.", 'Choose a file name that ends in .taxora.')
    return path


def _year(value) -> int:
    if type(value) is not int or value < 2010 or value > 2**63 - 1:
        raise refuse('Client file', 'Tax year', "Tax year must be an integer from 2010 onward.", 'Use a supported tax year.')
    return value


def _revision(value) -> int:
    if type(value) is not int or value < 0 or value >= 2**63 - 1:
        raise refuse('Client file', 'Revision', "Expected revision must be a nonnegative integer.", 'Use a positive revision number from the revision list.')
    return value


def _text(value, field: str, *, required=True) -> str:
    if type(value) is not str or "\0" in value or (required and not value.strip()):
        raise refuse('Client file', 'Draft data', f"{field} must be {'nonempty ' if required else ''}text.", 'Correct the value named in the message, then try again.')
    value.encode("utf-8")
    return value


def _timestamp(value) -> None:
    if type(value) is not str or not value.endswith("Z"):
        raise refuse('Client file', 'Time', "Invalid UTC timestamp.", 'Use a UTC timestamp that ends in Z.')
    if datetime.fromisoformat(value).utcoffset().total_seconds() != 0:
        raise refuse('Client file', 'Time', "Invalid UTC timestamp.", 'Use a UTC timestamp that ends in Z.')


def _canonical(data: dict) -> tuple[str, str]:
    if type(data) is not dict:
        raise refuse('Client file', 'Draft data', "Draft data must be a JSON object.", 'Use only JSON object keys, lists, text, integers, booleans, null and decimal strings.')
    active = set()

    def check(value, depth=0):
        if depth > 100:
            raise refuse('Client file', 'Draft data', "Draft data is nested too deeply.", 'Use only JSON object keys, lists, text, integers, booleans, null and decimal strings.')
        kind = type(value)
        if kind in (str, int, bool, type(None)):
            return
        if kind not in (dict, list):
            raise refuse('Client file', 'Draft data', "Use JSON values and decimal strings; floats are not accepted.", 'Use only JSON object keys, lists, text, integers, booleans, null and decimal strings.')
        marker = id(value)
        if marker in active:
            raise refuse('Client file', 'Return identity', "Draft data cannot contain cycles.", 'Use only JSON object keys, lists, text, integers, booleans, null and decimal strings.')
        active.add(marker)
        try:
            if kind is dict:
                for key, item in value.items():
                    if type(key) is not str:
                        raise refuse('Client file', 'Draft data', "JSON object keys must be strings.", 'Use only JSON object keys, lists, text, integers, booleans, null and decimal strings.')
                    normalized = key.casefold().replace("_", "").replace("-", "").replace(" ", "")
                    if normalized in _CREDENTIAL_KEYS:
                        raise refuse('Client file', 'Client details', "Credentials must not be stored in client drafts.", 'Remove the credential from the draft data.')
                    check(item, depth + 1)
            else:
                for item in value:
                    check(item, depth + 1)
        finally:
            active.remove(marker)

    check(data)
    try:
        encoded = json.dumps(data, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False)
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    except (TypeError, ValueError, UnicodeError, RecursionError) as exc:
        raise refuse('Client file', 'Draft data', "Draft data cannot be serialized as canonical JSON.", 'Use only JSON object keys, lists, text, integers, booleans, null and decimal strings.') from exc
    return encoded, digest


def _snapshot(row) -> dict:
    try:
        year = _year(row["tax_year"])
        revision = _revision(row["revision"])
        if revision == 0:
            raise refuse('Client file', 'Revision', "Stored revisions start at one.", 'Use a positive revision number from the revision list.')
        _timestamp(row["saved_at"])
        data = json.loads(row["data_json"])
        encoded, digest = _canonical(data)
        if encoded != row["data_json"] or digest != row["digest"]:
            raise refuse('Client file', 'Draft data', "Snapshot digest or canonical encoding does not match.", 'Correct the value named in the message, then try again.')
        return {"tax_year": year, "revision": revision, "data": data,
                "digest": digest, "saved_at": row["saved_at"]}
    except (ValueError, TypeError, KeyError, RecursionError) as exc:
        raise InvalidStoreError("Invalid or inconsistent draft snapshot.") from exc


def _connection(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=5.0,
                         isolation_level=None,
                         autocommit=sqlite3.LEGACY_TRANSACTION_CONTROL)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        return db
    except BaseException:
        db.close()
        raise


def _connection_readonly(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=5.0,
                         isolation_level=None,
                         autocommit=sqlite3.LEGACY_TRANSACTION_CONTROL)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        return db
    except BaseException:
        db.close()
        raise


def _configure(db: sqlite3.Connection) -> None:
    mode = db.execute("PRAGMA journal_mode=DELETE").fetchone()[0]
    if mode.lower() != "delete":
        raise StorageError("Rollback journaling could not be enabled.")
    db.execute("PRAGMA synchronous=FULL")
    if db.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise StorageError("Foreign key enforcement could not be enabled.")


def _safe_identity(source, fields) -> dict:
    if type(source) is not dict:
        return {}
    result = {}
    for key, shape in fields.items():
        if key not in source:
            continue
        value = source[key]
        if shape is None and type(value) is str:
            result[key] = value
        elif shape is not None and type(value) is dict:
            selected = _safe_identity(value, shape)
            if selected:
                result[key] = selected
    return result


def _fill_missing(target, proposed, prefix, copied, conflicts):
    for key in sorted(proposed):
        path = f"{prefix}.{key}"
        value = proposed[key]
        if key not in target:
            target[key] = value
            if type(value) is dict:
                _record_leaves(value, path, copied)
            else:
                copied.append(path)
        elif type(value) is dict and type(target[key]) is dict:
            _fill_missing(target[key], value, path, copied, conflicts)
        elif target[key] != value:
            conflicts.append(path)


def _record_leaves(value, prefix, paths):
    for key in sorted(value):
        path = f"{prefix}.{key}"
        if type(value[key]) is dict:
            _record_leaves(value[key], path, paths)
        else:
            paths.append(path)


def _append_audit(db, actor, action, detail):
    """Append one hash-chained entry inside the caller's transaction."""
    if not actor or not actor.strip() or not action or not action.strip():
        raise AuditError("Audit entries need an actor and an action.")
    last = db.execute("SELECT sequence, entry_hash FROM audit_log ORDER BY sequence DESC LIMIT 1").fetchone()
    previous = last[1] if last is not None else AuditLog.GENESIS
    seq = (last[0] if last is not None else 0) + 1
    entry = AuditEntry(seq, actor, action, detail, previous, _audit_digest(seq, actor, action, detail, previous))
    db.execute("INSERT INTO audit_log (sequence,actor,action,detail,previous_hash,entry_hash,at) VALUES (?,?,?,?,?,?,?)",
               (entry.sequence, entry.actor, entry.action, entry.detail, entry.previous_hash, entry.entry_hash, _now()))
    return entry


def _migrate_v1(db):
    """Upgrade a version 1 file in place: relax the synthetic check and add the audit log."""
    if db.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID:
        return
    if db.execute("PRAGMA user_version").fetchone()[0] != 1:
        return
    objects = {r["name"]: r for r in db.execute(
        "SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'")}
    if set(objects) != set(_SCHEMA_V1) or any(
            objects[n]["type"] != "table" or "".join(objects[n]["sql"].split()) != "".join(st.split())
            for n, st in _SCHEMA_V1.items()):
        raise InvalidStoreError("Unexpected or incomplete client schema.")
    try:
        db.execute("BEGIN IMMEDIATE")
        db.execute("ALTER TABLE client RENAME TO client_v1")
        db.execute(_SCHEMA["client"])
        db.execute("INSERT INTO client SELECT * FROM client_v1")
        db.execute("DROP TABLE client_v1")
        db.execute(_SCHEMA["audit_log"])
        _append_audit(db, "system", "migrate_schema", "version 1 to 2")
        db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise


class ClientStore:
    """A single synthetic client's transactional, versioned SQLite store."""

    def __init__(self, path):
        self.path = _path(path)
        self._db = None
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        with self.path.open("rb") as handle:
            if handle.read(4) in (b"TXEN", b"TXBK", b"TXBA"):
                raise InvalidStoreError(
                    "This file is encrypted or is a backup archive; it cannot be opened as a plain client file. "
                    "Use the password with taxora.encrypted_storage (or --decrypt-client).")
        try:
            self._db = _connection(self.path)
            _migrate_v1(self._db)
            with self._transaction(write=False):
                self._validate()
            _configure(self._db)
        except BaseException as exc:
            self.close()
            corrupt = isinstance(exc, sqlite3.DatabaseError) and (
                getattr(exc, "sqlite_errorcode", 0) & 0xFF
            ) in (sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB)
            if corrupt or isinstance(exc, (ValueError, TypeError)):
                raise InvalidStoreError("Unsupported or malformed .taxora client file.") from exc
            raise

    @classmethod
    def open_readonly(cls, path):
        """Open a .taxora client file for reading only. Never migrates or writes."""
        store = cls.__new__(cls)
        store.path = _path(path)
        store._db = None
        if not store.path.is_file():
            raise FileNotFoundError(store.path)
        try:
            store._db = _connection_readonly(store.path)
            version = store._db.execute("PRAGMA user_version").fetchone()[0]
            if version != SCHEMA_VERSION:
                raise InvalidStoreError(
                    "The client schema version is not supported for read-only import.")
            with store._transaction(write=False):
                store._validate()
            return store
        except BaseException as exc:
            store.close()
            if isinstance(exc, InvalidStoreError):
                raise
            corrupt = isinstance(exc, sqlite3.DatabaseError) and (
                getattr(exc, "sqlite_errorcode", 0) & 0xFF
            ) in (sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB)
            if corrupt or isinstance(exc, (ValueError, TypeError)):
                raise InvalidStoreError("Unsupported or malformed .taxora client file.") from exc
            raise

    @classmethod
    def create(cls, path, *, client_number: str, client_code: str,
               display_name: str, entity_type: str, synthetic: bool = True,
               acknowledge_unencrypted: bool = False):
        if type(synthetic) is not bool:
            raise refuse('Client file', 'Client details', "synthetic must be true or false.", 'Use a valid synthetic client file; schema v2 accepts synthetic development data only.')
        if synthetic is False and acknowledge_unencrypted is not True:
            raise refuse('Client file', 'Client details', "A client with real taxpayer data is stored unencrypted in version 1; "
                "pass acknowledge_unencrypted=True to accept that.", 'Pass acknowledge_unencrypted=True to accept an unencrypted real-data file, or use an encrypted client.')
        values = [_text(value, key) for key, value in (
            ("client_number", client_number), ("client_code", client_code),
            ("display_name", display_name), ("entity_type", entity_type))]
        destination = _path(path)
        descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(descriptor)
        db = None
        try:
            db = _connection(destination)
            _configure(db)
            db.execute("BEGIN IMMEDIATE")
            for statement in _SCHEMA.values():
                db.execute(statement)
            db.execute(f"PRAGMA application_id={APPLICATION_ID}")
            db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            stamp = _now()
            db.execute(
                "INSERT INTO client (singleton,client_id,client_number,client_code,"
                "display_name,entity_type,preparer,reviewer,synthetic,created_at,updated_at) "
                "VALUES (1,?,?,?,?,?,'','',?,?,?)",
                (str(uuid4()), *values, 1 if synthetic else 0, stamp, stamp),
            )
            _append_audit(db, "system", "create_client",
                          "synthetic" if synthetic else "real data, unencrypted file acknowledged")
            db.execute("COMMIT")
            db.close()
            db = None
            return cls(destination)
        except BaseException:
            if db is not None:
                db.close()
            destination.unlink(missing_ok=True)
            raise

    def _ensure_open(self):
        if self._db is None:
            raise StorageError("The client store is closed.")
        return self._db

    @contextmanager
    def _transaction(self, *, write=True):
        db = self._ensure_open()
        try:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise

    def _validate(self):
        db = self._ensure_open()
        if db.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID:
            raise InvalidStoreError("This is not a Taxora client file.")
        if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
            raise InvalidStoreError("The client schema version is not supported.")
        objects = db.execute(
            "SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
        ).fetchall()
        actual = {row["name"]: row for row in objects}
        if len(objects) != len(_SCHEMA) or set(actual) != set(_SCHEMA):
            raise InvalidStoreError("Unexpected or incomplete client schema.")
        for name, statement in _SCHEMA.items():
            row = actual[name]
            if row["type"] != "table" or "".join(row["sql"].split()) != "".join(statement.split()):
                raise InvalidStoreError("The client schema definition does not match version 2.")
        if db.execute("PRAGMA quick_check").fetchall()[0][0] != "ok":
            raise InvalidStoreError("SQLite integrity validation failed.")
        if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise InvalidStoreError("A client history reference is broken.")
        clients = db.execute("SELECT * FROM client").fetchall()
        if len(clients) != 1:
            raise InvalidStoreError("The client file must have exactly one client.")
        client = dict(clients[0])
        if (client["singleton"] != 1 or client["synthetic"] not in (0, 1)
                or str(UUID(client["client_id"])) != client["client_id"]):
            raise InvalidStoreError("Invalid permanent identity or synthetic-data marker.")
        for field in ("client_number", "client_code", "display_name", "entity_type"):
            _text(client[field], field)
        for field in ("preparer", "reviewer"):
            _text(client[field], field, required=False)
        _timestamp(client["created_at"])
        _timestamp(client["updated_at"])
        log = AuditLog()
        for row in db.execute("SELECT * FROM audit_log ORDER BY sequence"):
            log.entries.append(AuditEntry(row["sequence"], row["actor"], row["action"], row["detail"],
                                          row["previous_hash"], row["entry_hash"]))
        if not log.verify():
            raise InvalidStoreError("The audit log hash chain is broken.")
        for row in db.execute("SELECT * FROM drafts ORDER BY tax_year"):
            current = _snapshot(row)
            history = db.execute(
                "SELECT * FROM draft_history WHERE tax_year=? ORDER BY revision",
                (current["tax_year"],),
            ).fetchall()
            last = None
            for expected, entry in enumerate(history, start=1):
                last = _snapshot(entry)
                if last["revision"] != expected:
                    raise InvalidStoreError("Draft revision history is not contiguous.")
            if last != current:
                raise InvalidStoreError("Current draft and version history disagree.")

    @property
    def client(self) -> dict:
        row = self._ensure_open().execute("SELECT * FROM client WHERE singleton=1").fetchone()
        if row is None:
            raise InvalidStoreError("The permanent client identity is missing.")
        result = dict(row)
        result.pop("singleton")
        result["synthetic"] = bool(result["synthetic"])
        return result

    def update_client(self, **changes) -> dict:
        actor = changes.pop("_actor", None)
        if not set(changes) <= _EDITABLE:
            raise refuse('Client file', 'Client details', "Only client_code, display_name, preparer, and reviewer may be updated.", 'Check the client file or client details named in the message.')
        for field, value in changes.items():
            _text(value, field, required=field in {"client_code", "display_name"})
        if not changes:
            return self.client
        with self._transaction() as db:
            columns = sorted(changes)
            assignments = ",".join(f"{column}=?" for column in columns)
            db.execute(f"UPDATE client SET {assignments},updated_at=? WHERE singleton=1",
                       (*[changes[column] for column in columns], _now()))
            who = _text(actor, "actor").strip() if actor is not None else (
                db.execute("SELECT preparer FROM client").fetchone()[0] or "unknown")
            _append_audit(db, who, "update_client", ",".join(columns))
            return self.client

    def _get(self, tax_year):
        row = self._ensure_open().execute(
            "SELECT * FROM drafts WHERE tax_year=?", (tax_year,)
        ).fetchone()
        return _snapshot(row) if row is not None else None

    def get_draft(self, tax_year: int):
        return self._get(_year(tax_year))

    def list_years(self) -> list[int]:
        return [row[0] for row in self._ensure_open().execute(
            "SELECT tax_year FROM drafts ORDER BY tax_year"
        )]

    def audit_entries(self) -> list[dict]:
        return [dict(r) for r in self._ensure_open().execute("SELECT * FROM audit_log ORDER BY sequence")]

    def record_audit(self, actor: str, action: str, detail: str = "") -> dict:
        """Append an audit entry (open, print, export, review ...) for this client."""
        try:
            with self._transaction():
                entry = _append_audit(self._db, actor, action, detail)
        except AuditError as exc:
            raise refuse('Client file', 'Draft data', str(exc), 'Correct the value named in the message, then try again.') from None
        return {"sequence": entry.sequence, "entry_hash": entry.entry_hash}

    def history(self, tax_year: int) -> list[dict]:
        year = _year(tax_year)
        return [_snapshot(row) for row in self._ensure_open().execute(
            "SELECT * FROM draft_history WHERE tax_year=? ORDER BY revision", (year,)
        )]

    def _save(self, tax_year, encoded, digest, expected_revision, *,
              action="save_draft", note="", actor=None):
        db = self._ensure_open()
        row = db.execute("SELECT revision FROM drafts WHERE tax_year=?", (tax_year,)).fetchone()
        actual = row[0] if row is not None else 0
        if actual != expected_revision:
            raise VersionConflict(tax_year, expected_revision, actual)
        revision = actual + 1
        stamp = _now()
        values = (tax_year, revision, encoded, digest, stamp)
        db.execute(
            "INSERT INTO drafts (tax_year,revision,data_json,digest,saved_at) "
            "VALUES (?,?,?,?,?) ON CONFLICT(tax_year) DO UPDATE SET "
            "revision=excluded.revision,data_json=excluded.data_json,"
            "digest=excluded.digest,saved_at=excluded.saved_at", values,
        )
        db.execute(
            "INSERT INTO draft_history (tax_year,revision,data_json,digest,saved_at) "
            "VALUES (?,?,?,?,?)", values,
        )
        who = _text(actor, "actor").strip() if actor is not None else (
            db.execute("SELECT preparer FROM client").fetchone()[0] or "unknown")
        detail = f"year {tax_year} revision {revision} digest {digest}" + note
        _append_audit(db, who, action, detail)
        return {"tax_year": tax_year, "revision": revision, "data": json.loads(encoded),
                "digest": digest, "saved_at": stamp}

    def save_draft(self, tax_year: int, data: dict, *, expected_revision: int, actor=None) -> dict:
        year, revision = _year(tax_year), _revision(expected_revision)
        if actor is not None:
            _text(actor, "actor")
        encoded, digest = _canonical(data)
        with self._transaction():
            return self._save(year, encoded, digest, revision, actor=actor)

    def autosave_draft(self, tax_year: int, data: dict, *, expected_revision: int, actor=None) -> dict:
        """Save a draft snapshot flagged as an autosave.

        Autosave uses the same revision check as an explicit save: a stale
        expected_revision raises VersionConflict and never overwrites a newer
        edit. All-or-nothing history and audit entries roll back on failure.
        """
        year, revision = _year(tax_year), _revision(expected_revision)
        if actor is not None:
            _text(actor, "actor")
        encoded, digest = _canonical(data)
        with self._transaction():
            return self._save(year, encoded, digest, revision, action="autosave_draft", actor=actor)

    def get_revision(self, tax_year: int, revision: int) -> dict:
        """Return the recorded snapshot for one historical revision."""
        year, number = _year(tax_year), _revision(revision)
        if number < 1:
            raise refuse('Client file', 'Revision', "Revision numbers start at one.", 'Use a positive revision number from the revision list.')
        row = self._ensure_open().execute(
            "SELECT * FROM draft_history WHERE tax_year=? AND revision=?", (year, number)
        ).fetchone()
        if row is None:
            raise refuse('Client file', 'Tax year', f"Tax year {year} has no revision {number}.", 'Use a positive revision number from the revision list.')
        return _snapshot(row)

    def restore_revision(self, tax_year: int, revision: int, *, expected_revision: int, actor=None) -> dict:
        """Restore an older revision as a new revision; no history is removed."""
        year = _year(tax_year)
        expected = _revision(expected_revision)
        if actor is not None:
            _text(actor, "actor")
        old = self.get_revision(year, revision)
        encoded, digest = _canonical(old["data"])
        with self._transaction():
            return self._save(
                year, encoded, digest, expected, action="restore_revision",
                note=f" restored_from {old['revision']}", actor=actor,
            )

    def revision_history(self, tax_year: int) -> list[dict]:
        """List revision metadata (no data payload) with the audit action."""
        year = _year(tax_year)
        db = self._ensure_open()
        actions = {}
        pattern = re.compile(r"^year (\d+) revision (\d+) digest ([0-9a-f]{64})(?: |$)")
        for row in db.execute(
                "SELECT action, detail FROM audit_log "
                "WHERE action IN ('save_draft','autosave_draft','restore_revision') ORDER BY sequence"):
            match = pattern.match(row["detail"])
            if match is not None:
                actions[(int(match.group(1)), int(match.group(2)), match.group(3))] = row["action"]
        rows = db.execute(
            "SELECT tax_year, revision, digest, saved_at FROM draft_history "
            "WHERE tax_year=? ORDER BY revision", (year,)
        ).fetchall()
        return [{"tax_year": row["tax_year"], "revision": row["revision"],
                 "digest": row["digest"], "saved_at": row["saved_at"],
                 "action": actions.get((row["tax_year"], row["revision"], row["digest"]), "saved")}
                for row in rows]

    def transfer_identity(self, source_year: int, target_year: int,
                          *, expected_revision: int = 0) -> dict:
        source_year, target_year = _year(source_year), _year(target_year)
        revision = _revision(expected_revision)
        if source_year == target_year:
            raise refuse('Client file', 'Tax year', "Identity transfer requires two different tax years.", 'Use a supported tax year.')
        with self._transaction():
            source = self._get(source_year)
            if source is None:
                raise refuse('Client file', 'Tax year', "The source tax year has no saved draft.", 'Use a supported tax year.')
            target = self._get(target_year)
            data = target["data"] if target is not None else {}
            identity = data.setdefault("identity", {})
            transfers = data.setdefault("_transfer_history", [])
            if type(identity) is not dict or type(transfers) is not list:
                raise refuse('Client file', 'Return identity', "Target identity and transfer history must retain their expected shape.", 'Correct the return identity or relationship field named in the message.')
            copied, conflicts = [], []
            proposed = _safe_identity(source["data"].get("identity"), _IDENTITY_FIELDS)
            _fill_missing(identity, proposed, "identity", copied, conflicts)
            transfers.append({
                "source_year": source_year, "source_revision": source["revision"],
                "source_digest": source["digest"], "target_year": target_year,
                "requires_confirmation": True,
                "copied_fields": sorted(copied), "conflicting_fields": sorted(conflicts),
            })
            encoded, digest = _canonical(data)
            return self._save(target_year, encoded, digest, revision)

    def backup(self, destination) -> Path:
        source = self._ensure_open()
        destination = _path(destination)
        descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(descriptor)
        target = None
        try:
            target = _connection(destination)
            _configure(target)
            source.backup(target)
            target.close()
            target = None
            with ClientStore(destination):
                pass
            with destination.open("r+b") as handle:
                os.fsync(handle.fileno())
            return destination
        except BaseException:
            if target is not None:
                target.close()
            destination.unlink(missing_ok=True)
            raise

    def close(self):
        if self._db is not None:
            self._db.close()
            self._db = None

    def __enter__(self):
        self._ensure_open()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

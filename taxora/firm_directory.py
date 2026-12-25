"""Persistent firm user directory for Taxora.

A firm file holds the firm name, its users (id, display name, role, active
flag) and a hash-chained audit log.  It uses the same SQLite patterns as the
client store: one file, manual transactions, integrity validation on open and
fail-closed errors.

Scope: user records and role-based access only.  No credential is stored and
no authentication is performed here; a caller that needs sign-in must do it
outside this module and then hand the user id to :meth:`FirmDirectory.guarded_store`.
Every change requires an active firm user with ``Permission.MANAGE_USERS`` and
writes an audit entry with that user's display name.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
from uuid import UUID, uuid4

from taxora.audit_history import AuditEntry, AuditLog, AuditError, _digest as _audit_digest
from taxora.firm_access import FirmAccess, FirmAccessError, FirmUser, GuardedStore, Role
from taxora.storage import InvalidStoreError, StorageError
from .diagnostics import refuse

APPLICATION_ID = 0x54584649  # "TXFI"
SCHEMA_VERSION = 1
_SUFFIX = ".taxora-firm"

_SCHEMA = {
    "firm_meta": """CREATE TABLE firm_meta (
        singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
        firm_id TEXT NOT NULL UNIQUE,
        firm_name TEXT NOT NULL,
        revision INTEGER NOT NULL CHECK (revision >= 0),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""",
    "firm_users": """CREATE TABLE firm_users (
        user_id TEXT PRIMARY KEY,
        display_name TEXT NOT NULL,
        role TEXT NOT NULL CHECK (role IN ('owner','admin','preparer','reviewer')),
        active INTEGER NOT NULL CHECK (active IN (0, 1)),
        updated_at TEXT NOT NULL
    )""",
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


class FirmDirectoryError(StorageError):
    """The firm directory cannot perform the requested operation."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _path(value) -> Path:
    path = Path(value).expanduser().resolve()
    if path.suffix.lower() != _SUFFIX:
        raise refuse('Firm Directory', 'n/a', f"Firm files must use the {_SUFFIX} extension.", f"Firm files must use the {_SUFFIX} extension.")
    return path


def _text(value, field: str) -> str:
    if type(value) is not str or not value.strip() or "\0" in value:
        raise refuse('Firm Directory', 'n/a', f"{field} must be nonempty text.", f"{field} must be nonempty text.")
    return value


def _connection(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=5.0,
                         isolation_level=None,
                         autocommit=sqlite3.LEGACY_TRANSACTION_CONTROL)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema=OFF")
        return db
    except BaseException:
        db.close()
        raise


def _append_audit(db, actor: str, action: str, detail: str) -> AuditEntry:
    if not actor or not actor.strip() or not action or not action.strip():
        raise AuditError("Audit entries need an actor and an action.")
    last = db.execute("SELECT sequence, entry_hash FROM audit_log ORDER BY sequence DESC LIMIT 1").fetchone()
    previous = last[1] if last is not None else AuditLog.GENESIS
    seq = (last[0] if last is not None else 0) + 1
    entry = AuditEntry(seq, actor, action, detail, previous,
                       _audit_digest(seq, actor, action, detail, previous))
    db.execute(
        "INSERT INTO audit_log (sequence,actor,action,detail,previous_hash,entry_hash,at) VALUES (?,?,?,?,?,?,?)",
        (entry.sequence, entry.actor, entry.action, entry.detail, entry.previous_hash, entry.entry_hash, _now()),
    )
    return entry


class FirmDirectory:
    """A validated, transactional firm user file (``.taxora-firm``)."""

    def __init__(self, path):
        self.path = _path(path)
        self._db = None
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        try:
            self._db = _connection(self.path)
            with self._transaction(write=False):
                self._validate()
            mode = self._db.execute("PRAGMA journal_mode=DELETE").fetchone()[0]
            if mode.lower() != "delete":
                raise FirmDirectoryError("Rollback journaling could not be enabled.")
            self._db.execute("PRAGMA synchronous=FULL")
        except BaseException as exc:
            self.close()
            corrupt = isinstance(exc, sqlite3.DatabaseError) and (
                getattr(exc, "sqlite_errorcode", 0) & 0xFF
            ) in (sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB)
            if corrupt or isinstance(exc, (ValueError, TypeError)):
                raise InvalidStoreError("Unsupported or malformed firm directory file.") from exc
            raise

    @classmethod
    def create(cls, path, *, firm_name: str, owner: FirmUser):
        """Create a firm file with its first active owner."""
        name = _text(firm_name, "firm_name")
        if not isinstance(owner, FirmUser) or owner.role is not Role.OWNER or owner.active is not True:
            raise FirmAccessError("A new firm directory needs an active owner.")
        destination = _path(path)
        descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(descriptor)
        db = None
        try:
            db = _connection(destination)
            db.execute("BEGIN IMMEDIATE")
            for statement in _SCHEMA.values():
                db.execute(statement)
            db.execute(f"PRAGMA application_id={APPLICATION_ID}")
            db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            stamp = _now()
            db.execute(
                "INSERT INTO firm_meta (singleton,firm_id,firm_name,revision,created_at,updated_at) "
                "VALUES (1,?,?,0,?,?)",
                (str(uuid4()), name, stamp, stamp),
            )
            db.execute(
                "INSERT INTO firm_users (user_id,display_name,role,active,updated_at) VALUES (?,?,?,?,?)",
                (owner.user_id, owner.display_name, owner.role.value, 1, stamp),
            )
            _append_audit(db, owner.display_name, "create_firm", f"firm {name!r}; owner {owner.user_id}")
            db.execute("COMMIT")
            db.close()
            db = None
            return cls(destination)
        except BaseException:
            if db is not None:
                try:
                    if db.in_transaction:
                        db.execute("ROLLBACK")
                finally:
                    db.close()
            destination.unlink(missing_ok=True)
            raise

    def _ensure_open(self):
        if self._db is None:
            raise StorageError("The firm directory is closed.")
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
            raise InvalidStoreError("This is not a Taxora firm directory file.")
        if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
            raise InvalidStoreError("The firm directory schema version is not supported.")
        objects = db.execute(
            "SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
        ).fetchall()
        actual = {row["name"]: row for row in objects}
        if len(objects) != len(_SCHEMA) or set(actual) != set(_SCHEMA):
            raise InvalidStoreError("Unexpected or incomplete firm directory schema.")
        for name, statement in _SCHEMA.items():
            row = actual[name]
            if row["type"] != "table" or "".join(row["sql"].split()) != "".join(statement.split()):
                raise InvalidStoreError(f"Firm directory table {name} does not match version 1.")
        if db.execute("PRAGMA quick_check").fetchall()[0][0] != "ok":
            raise InvalidStoreError("SQLite integrity validation failed.")
        meta = db.execute("SELECT * FROM firm_meta").fetchall()
        if len(meta) != 1 or meta[0]["singleton"] != 1 or meta[0]["revision"] < 0:
            raise InvalidStoreError("The firm directory must have exactly one firm record.")
        try:
            if str(UUID(meta[0]["firm_id"])) != meta[0]["firm_id"]:
                raise refuse('Firm Directory', 'n/a', "bad firm id", "bad firm id")
            _text(meta[0]["firm_name"], "firm_name")
        except ValueError:
            raise InvalidStoreError("Invalid firm directory identity.") from None
        rows = db.execute("SELECT * FROM firm_users ORDER BY user_id").fetchall()
        if not rows:
            raise InvalidStoreError("The firm directory has no users.")
        owners = 0
        for row in rows:
            try:
                user = FirmUser(row["user_id"], row["display_name"], row["role"], bool(row["active"]))
            except FirmAccessError:
                raise InvalidStoreError("Invalid firm user record.") from None
            if row["active"] not in (0, 1):
                raise InvalidStoreError("Invalid firm user active flag.")
            if user.active and user.role is Role.OWNER:
                owners += 1
        if owners == 0:
            raise InvalidStoreError("The firm directory needs an active owner.")
        log = AuditLog()
        for row in db.execute("SELECT * FROM audit_log ORDER BY sequence"):
            log.entries.append(AuditEntry(row["sequence"], row["actor"], row["action"], row["detail"],
                                          row["previous_hash"], row["entry_hash"]))
        if not log.verify():
            raise InvalidStoreError("The firm audit log hash chain is broken.")

    @property
    def firm_name(self) -> str:
        return self._ensure_open().execute("SELECT firm_name FROM firm_meta WHERE singleton=1").fetchone()[0]

    @property
    def revision(self) -> int:
        return self._ensure_open().execute("SELECT revision FROM firm_meta WHERE singleton=1").fetchone()[0]

    def access(self) -> FirmAccess:
        """Return an in-memory :class:`FirmAccess` snapshot of the stored users."""
        rows = self._ensure_open().execute(
            "SELECT user_id, display_name, role, active FROM firm_users ORDER BY user_id"
        ).fetchall()
        return FirmAccess([
            FirmUser(r["user_id"], r["display_name"], r["role"], bool(r["active"])) for r in rows
        ])

    def users(self) -> list[FirmUser]:
        rows = self._ensure_open().execute(
            "SELECT user_id, display_name, role, active FROM firm_users ORDER BY user_id"
        ).fetchall()
        return [FirmUser(r["user_id"], r["display_name"], r["role"], bool(r["active"])) for r in rows]

    def _require_manager(self, actor: str) -> FirmUser:
        from taxora.firm_access import Permission
        try:
            return self.access().require(actor, Permission.MANAGE_USERS)
        except FirmAccessError as exc:
            raise FirmDirectoryError(str(exc)) from None
        except PermissionError as exc:
            raise FirmDirectoryError(str(exc)) from None

    def add_user(self, user: FirmUser, *, actor: str) -> FirmUser:
        """Add a user.  ``actor`` must be an active user with MANAGE_USERS."""
        manager = self._require_manager(actor)
        if not isinstance(user, FirmUser):
            raise FirmAccessError("Add a FirmUser.")
        with self._transaction() as db:
            exists = db.execute("SELECT 1 FROM firm_users WHERE user_id=?", (user.user_id,)).fetchone()
            if exists is not None:
                raise FirmDirectoryError(f"Duplicate firm user {user.user_id!r}.")
            stamp = _now()
            db.execute(
                "INSERT INTO firm_users (user_id,display_name,role,active,updated_at) VALUES (?,?,?,?,?)",
                (user.user_id, user.display_name, user.role.value, 1 if user.active else 0, stamp),
            )
            db.execute(
                "UPDATE firm_meta SET revision=revision+1, updated_at=? WHERE singleton=1", (stamp,)
            )
            _append_audit(db, manager.display_name, "add_user",
                          f"user {user.user_id} role {user.role.value} active {user.active}")
        return user

    def deactivate_user(self, user_id: str, *, actor: str) -> FirmUser:
        """Deactivate a user.  The last active owner cannot be deactivated."""
        manager = self._require_manager(actor)
        with self._transaction() as db:
            row = db.execute(
                "SELECT user_id, display_name, role, active FROM firm_users WHERE user_id=?", (user_id,)
            ).fetchone()
            if row is None:
                raise FirmDirectoryError(f"Unknown firm user {user_id!r}.")
            if row["role"] == Role.OWNER.value and row["active"]:
                active_owners = db.execute(
                    "SELECT COUNT(*) FROM firm_users WHERE role='owner' AND active=1"
                ).fetchone()[0]
                if active_owners <= 1:
                    raise FirmDirectoryError("The last active owner cannot be deactivated.")
            updated = FirmUser(row["user_id"], row["display_name"], row["role"], False)
            stamp = _now()
            db.execute("UPDATE firm_users SET active=0, updated_at=? WHERE user_id=?", (stamp, user_id))
            db.execute(
                "UPDATE firm_meta SET revision=revision+1, updated_at=? WHERE singleton=1", (stamp,)
            )
            _append_audit(db, manager.display_name, "deactivate_user", f"user {user_id}")
        return updated

    def audit_entries(self) -> list[dict]:
        return [dict(r) for r in self._ensure_open().execute("SELECT * FROM audit_log ORDER BY sequence")]

    def guarded_store(self, client_store, user_id: str) -> GuardedStore:
        """Wrap an open client store with the stored user's role checks."""
        return GuardedStore(client_store, self.access(), user_id)

    def close(self):
        if self._db is not None:
            self._db.close()
            self._db = None

    def __enter__(self):
        self._ensure_open()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

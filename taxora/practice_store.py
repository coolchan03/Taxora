"""Persistent storage for the headless practice desk.

Saves and loads one :class:`taxora.practice.PracticeManager` (cases, deadlines,
document requests, billing charges and payments, signature evidence) in a
single SQLite file with a schema version, a content digest, a revision counter
and a hash-chained audit log.  A save writes the whole snapshot in one
transaction: any failure rolls back and leaves the last saved state intact.

The store does not encrypt, file returns, sign anything or provide sign-in.
Callers are responsible for access checks around it.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import date, datetime, timezone
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from uuid import UUID, uuid4

from taxora.audit_history import AuditEntry, AuditLog, AuditError, _digest as _audit_digest
from taxora.practice import (
    BillingLedger, Deadline, DeadlineTracker, DocumentCenter, DocumentRequest, PracticeCase,
    PracticeError, PracticeManager, SignatureEvidence, SignatureLog, WORKFLOW_STATUSES,
)
from taxora.storage import InvalidStoreError, StorageError
from .diagnostics import refuse

APPLICATION_ID = 0x54585052  # "TXPR"
SCHEMA_VERSION = 1
_SUFFIX = ".taxora-practice"

_SCHEMA = {
    "practice_meta": """CREATE TABLE practice_meta (
        singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
        desk_id TEXT NOT NULL UNIQUE,
        revision INTEGER NOT NULL CHECK (revision >= 0),
        digest TEXT NOT NULL CHECK (length(digest) = 64),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""",
    "cases": """CREATE TABLE cases (
        client_id TEXT NOT NULL,
        tax_year INTEGER NOT NULL,
        form TEXT NOT NULL,
        status TEXT NOT NULL,
        preparer TEXT NOT NULL,
        reviewer TEXT NOT NULL,
        history_json TEXT NOT NULL,
        PRIMARY KEY (client_id, tax_year, form)
    )""",
    "deadlines": """CREATE TABLE deadlines (
        client_id TEXT NOT NULL,
        tax_year INTEGER NOT NULL,
        form TEXT NOT NULL,
        original_due_date TEXT NOT NULL,
        extended_due_date TEXT NOT NULL,
        extension_filed INTEGER NOT NULL CHECK (extension_filed IN (0, 1)),
        source TEXT NOT NULL,
        PRIMARY KEY (client_id, tax_year, form)
    )""",
    "document_requests": """CREATE TABLE document_requests (
        request_id TEXT PRIMARY KEY,
        client_id TEXT NOT NULL,
        tax_year INTEGER NOT NULL,
        description TEXT NOT NULL,
        received_json TEXT NOT NULL
    )""",
    "charges": """CREATE TABLE charges (
        invoice_id TEXT PRIMARY KEY,
        client_id TEXT NOT NULL,
        tax_year INTEGER NOT NULL,
        description TEXT NOT NULL,
        amount TEXT NOT NULL,
        issued_on TEXT NOT NULL,
        due_on TEXT NOT NULL
    )""",
    "payments": """CREATE TABLE payments (
        invoice_id TEXT NOT NULL REFERENCES charges(invoice_id) ON DELETE CASCADE,
        sequence INTEGER NOT NULL CHECK (sequence > 0),
        amount TEXT NOT NULL,
        paid_on TEXT NOT NULL,
        PRIMARY KEY (invoice_id, sequence)
    )""",
    "signatures": """CREATE TABLE signatures (
        document_id TEXT PRIMARY KEY,
        client_id TEXT NOT NULL,
        tax_year INTEGER NOT NULL,
        signer_name TEXT NOT NULL,
        signer_role TEXT NOT NULL,
        signed_on TEXT NOT NULL,
        method TEXT NOT NULL,
        evidence_sha256 TEXT,
        recorded_at TEXT NOT NULL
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

class PracticeStoreError(StorageError):
    """The practice store cannot perform the requested operation."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _path(value) -> Path:
    path = Path(value).expanduser().resolve()
    if path.suffix.lower() != _SUFFIX:
        raise refuse('Practice Store', 'n/a', f"Practice files must use the {_SUFFIX} extension.", f"Practice files must use the {_SUFFIX} extension.")
    return path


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


def _snapshot(manager: PracticeManager) -> dict:
    """Plain JSON data for a manager.  Raises PracticeError for bad objects."""
    if not isinstance(manager, PracticeManager):
        raise PracticeError("Save a PracticeManager.")
    cases = []
    for key in sorted(manager.cases):
        case = manager.cases[key]
        if not isinstance(case, PracticeCase):
            raise PracticeError("A case entry is not a PracticeCase.")
        cases.append({"client_id": case.client_id, "tax_year": case.tax_year, "form": case.form,
                      "status": case.status, "preparer": case.preparer, "reviewer": case.reviewer,
                      "history": case.history})
    deadlines = []
    for key in sorted(manager.deadlines._deadlines):
        item = manager.deadlines._deadlines[key]
        if not isinstance(item, Deadline):
            raise PracticeError("A deadline entry is not a Deadline.")
        deadlines.append({"client_id": item.client_id, "tax_year": item.tax_year, "form": item.form,
                          "original_due_date": item.original_due_date.isoformat(),
                          "extended_due_date": item.extended_due_date.isoformat(),
                          "extension_filed": item.extension_filed, "source": item.source})
    requests = []
    for key in sorted(manager.documents._requests):
        item = manager.documents._requests[key]
        if not isinstance(item, DocumentRequest):
            raise PracticeError("A document request entry is invalid.")
        requests.append({"request_id": item.request_id, "client_id": item.client_id,
                         "tax_year": item.tax_year, "description": item.description,
                         "received_document_ids": list(item.received_document_ids)})
    charges = []
    for invoice_id in sorted(manager.billing._charges):
        entry = manager.billing._charges[invoice_id]
        payments = entry.get("payments")
        if type(payments) is not list:
            raise PracticeError("Billing payments must be a list.")
        charges.append({
            "invoice_id": entry["invoice_id"], "client_id": entry["client_id"],
            "tax_year": entry["tax_year"], "description": entry["description"],
            "amount": str(entry["amount"]), "issued_on": entry["issued_on"].isoformat(),
            "due_on": entry["due_on"].isoformat(),
            "payments": [{"amount": str(p["amount"]), "paid_on": p["paid_on"].isoformat()}
                         for p in payments],
        })
    signatures = []
    for document_id in sorted(manager.signatures._records):
        item = manager.signatures._records[document_id]
        if not isinstance(item, SignatureEvidence):
            raise PracticeError("A signature entry is not SignatureEvidence.")
        signatures.append({"document_id": item.document_id, "client_id": item.client_id,
                           "tax_year": item.tax_year, "signer_name": item.signer_name,
                           "signer_role": item.signer_role, "signed_on": item.signed_on.isoformat(),
                           "method": item.method, "evidence_sha256": item.evidence_sha256,
                           "recorded_at": item.recorded_at})
    return {"cases": cases, "deadlines": deadlines, "document_requests": requests,
            "charges": charges, "signatures": signatures}


def _digest(snapshot: dict) -> str:
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


_EMPTY_SNAPSHOT = {"cases": [], "deadlines": [], "document_requests": [], "charges": [],
                   "signatures": []}
_EMPTY_DIGEST = _digest(_EMPTY_SNAPSHOT)


def _restore(snapshot: dict) -> PracticeManager:
    manager = PracticeManager()
    for row in snapshot["cases"]:
        case = PracticeCase(row["client_id"], row["tax_year"], row["form"],
                           preparer=row["preparer"], reviewer=row["reviewer"])
        if row["status"] not in WORKFLOW_STATUSES:
            raise PracticeError("Unknown workflow status in the practice file.")
        case.status = row["status"]
        history = row["history"]
        if type(history) is not list or any(type(h) is not dict for h in history):
            raise PracticeError("Case history must be a list of records.")
        case.history = list(history)
        if case.key in manager.cases:
            raise PracticeError("Duplicate case key in the practice file.")
        manager.cases[case.key] = case
    for row in snapshot["deadlines"]:
        item = Deadline(row["client_id"], row["tax_year"], row["form"],
                        date.fromisoformat(row["original_due_date"]),
                        date.fromisoformat(row["extended_due_date"]),
                        row["extension_filed"], row["source"])
        if item.key in manager.deadlines._deadlines:
            raise PracticeError("Duplicate deadline key in the practice file.")
        manager.deadlines._deadlines[item.key] = item
    for row in snapshot["document_requests"]:
        item = DocumentRequest(row["request_id"], row["client_id"], row["tax_year"],
                               row["description"], list(row["received_document_ids"]))
        if item.request_id in manager.documents._requests:
            raise PracticeError("Duplicate document request id in the practice file.")
        manager.documents._requests[item.request_id] = item
    for row in snapshot["charges"]:
        invoice_id = row["invoice_id"]
        if invoice_id in manager.billing._charges:
            raise PracticeError("Duplicate invoice id in the practice file.")
        payments = [{"amount": Decimal(p["amount"]), "paid_on": date.fromisoformat(p["paid_on"])}
                    for p in row["payments"]]
        manager.billing._charges[invoice_id] = {
            "invoice_id": invoice_id, "client_id": row["client_id"], "tax_year": row["tax_year"],
            "description": row["description"], "amount": Decimal(row["amount"]),
            "issued_on": date.fromisoformat(row["issued_on"]),
            "due_on": date.fromisoformat(row["due_on"]), "payments": payments,
        }
    for row in snapshot["signatures"]:
        item = SignatureEvidence(row["document_id"], row["client_id"], row["tax_year"],
                                 row["signer_name"], row["signer_role"],
                                 date.fromisoformat(row["signed_on"]), row["method"],
                                 row["evidence_sha256"], row["recorded_at"])
        if item.document_id in manager.signatures._records:
            raise PracticeError("Duplicate signature document id in the practice file.")
        manager.signatures._records[item.document_id] = item
    return manager


def _write_snapshot(db, snapshot: dict) -> None:
    for table in ("payments", "charges", "cases", "deadlines", "document_requests", "signatures"):
        db.execute(f"DELETE FROM {table}")
    for row in snapshot["cases"]:
        db.execute(
            "INSERT INTO cases (client_id,tax_year,form,status,preparer,reviewer,history_json) "
            "VALUES (?,?,?,?,?,?,?)",
            (row["client_id"], row["tax_year"], row["form"], row["status"], row["preparer"],
             row["reviewer"], json.dumps(row["history"], sort_keys=True, separators=(",", ":"))),
        )
    for row in snapshot["deadlines"]:
        db.execute(
            "INSERT INTO deadlines (client_id,tax_year,form,original_due_date,extended_due_date,"
            "extension_filed,source) VALUES (?,?,?,?,?,?,?)",
            (row["client_id"], row["tax_year"], row["form"], row["original_due_date"],
             row["extended_due_date"], 1 if row["extension_filed"] else 0, row["source"]),
        )
    for row in snapshot["document_requests"]:
        db.execute(
            "INSERT INTO document_requests (request_id,client_id,tax_year,description,received_json) "
            "VALUES (?,?,?,?,?)",
            (row["request_id"], row["client_id"], row["tax_year"], row["description"],
             json.dumps(row["received_document_ids"], separators=(",", ":"))),
        )
    for row in snapshot["charges"]:
        db.execute(
            "INSERT INTO charges (invoice_id,client_id,tax_year,description,amount,issued_on,due_on) "
            "VALUES (?,?,?,?,?,?,?)",
            (row["invoice_id"], row["client_id"], row["tax_year"], row["description"],
             row["amount"], row["issued_on"], row["due_on"]),
        )
        for seq, payment in enumerate(row["payments"], start=1):
            db.execute(
                "INSERT INTO payments (invoice_id,sequence,amount,paid_on) VALUES (?,?,?,?)",
                (row["invoice_id"], seq, payment["amount"], payment["paid_on"]),
            )
    for row in snapshot["signatures"]:
        db.execute(
            "INSERT INTO signatures (document_id,client_id,tax_year,signer_name,signer_role,signed_on,"
            "method,evidence_sha256,recorded_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (row["document_id"], row["client_id"], row["tax_year"], row["signer_name"],
             row["signer_role"], row["signed_on"], row["method"], row["evidence_sha256"],
             row["recorded_at"]),
        )


class PracticeStore:
    """A validated, transactional practice desk file (``.taxora-practice``)."""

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
                raise PracticeStoreError("Rollback journaling could not be enabled.")
            self._db.execute("PRAGMA synchronous=FULL")
        except BaseException as exc:
            self.close()
            corrupt = isinstance(exc, sqlite3.DatabaseError) and (
                getattr(exc, "sqlite_errorcode", 0) & 0xFF
            ) in (sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB)
            if corrupt or isinstance(exc, (ValueError, TypeError, PracticeError, KeyError)):
                raise InvalidStoreError("Unsupported or malformed practice desk file.") from exc
            raise

    @classmethod
    def create(cls, path):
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
                "INSERT INTO practice_meta (singleton,desk_id,revision,digest,created_at,updated_at) "
                "VALUES (1,?,0,?,?,?)",
                (str(uuid4()), _EMPTY_DIGEST, stamp, stamp),
            )
            _append_audit(db, "system", "create_practice_desk", "empty desk")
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
            raise StorageError("The practice store is closed.")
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

    def _stored_snapshot(self, db) -> dict:
        try:
            charges = []
            for r in db.execute("SELECT * FROM charges ORDER BY invoice_id"):
                payments = [{"amount": p["amount"], "paid_on": p["paid_on"]}
                            for p in db.execute(
                                "SELECT * FROM payments WHERE invoice_id=? ORDER BY sequence",
                                (r["invoice_id"],))]
                charges.append({"invoice_id": r["invoice_id"], "client_id": r["client_id"],
                                "tax_year": r["tax_year"], "description": r["description"],
                                "amount": r["amount"], "issued_on": r["issued_on"],
                                "due_on": r["due_on"], "payments": payments})
            snapshot = {
                "cases": [{"client_id": r["client_id"], "tax_year": r["tax_year"], "form": r["form"],
                           "status": r["status"], "preparer": r["preparer"], "reviewer": r["reviewer"],
                           "history": json.loads(r["history_json"])}
                          for r in db.execute(
                              "SELECT * FROM cases ORDER BY client_id, tax_year, form")],
                "deadlines": [{"client_id": r["client_id"], "tax_year": r["tax_year"], "form": r["form"],
                               "original_due_date": r["original_due_date"],
                               "extended_due_date": r["extended_due_date"],
                               "extension_filed": bool(r["extension_filed"]), "source": r["source"]}
                              for r in db.execute(
                                  "SELECT * FROM deadlines ORDER BY client_id, tax_year, form")],
                "document_requests": [{"request_id": r["request_id"], "client_id": r["client_id"],
                                       "tax_year": r["tax_year"], "description": r["description"],
                                       "received_document_ids": json.loads(r["received_json"])}
                                      for r in db.execute(
                                          "SELECT * FROM document_requests ORDER BY request_id")],
                "charges": charges,
                "signatures": [{"document_id": r["document_id"], "client_id": r["client_id"],
                                "tax_year": r["tax_year"], "signer_name": r["signer_name"],
                                "signer_role": r["signer_role"], "signed_on": r["signed_on"],
                                "method": r["method"], "evidence_sha256": r["evidence_sha256"],
                                "recorded_at": r["recorded_at"]}
                               for r in db.execute("SELECT * FROM signatures ORDER BY document_id")],
            }
        except (ValueError, TypeError, sqlite3.DatabaseError) as exc:
            raise InvalidStoreError("Malformed practice desk rows.") from exc
        return snapshot

    def _validate(self):
        db = self._ensure_open()
        if db.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID:
            raise InvalidStoreError("This is not a Taxora practice desk file.")
        if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
            raise InvalidStoreError("The practice desk schema version is not supported.")
        objects = db.execute(
            "SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
        ).fetchall()
        actual = {row["name"]: row for row in objects}
        if len(objects) != len(_SCHEMA) or set(actual) != set(_SCHEMA):
            raise InvalidStoreError("Unexpected or incomplete practice desk schema.")
        for name, statement in _SCHEMA.items():
            row = actual[name]
            if row["type"] != "table" or "".join(row["sql"].split()) != "".join(statement.split()):
                raise InvalidStoreError(f"Practice desk table {name} does not match version 1.")
        if db.execute("PRAGMA quick_check").fetchall()[0][0] != "ok":
            raise InvalidStoreError("SQLite integrity validation failed.")
        if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise InvalidStoreError("A practice desk reference is broken.")
        meta = db.execute("SELECT * FROM practice_meta").fetchall()
        if len(meta) != 1 or meta[0]["singleton"] != 1 or meta[0]["revision"] < 0:
            raise InvalidStoreError("The practice file must have exactly one desk record.")
        if str(UUID(meta[0]["desk_id"])) != meta[0]["desk_id"]:
            raise InvalidStoreError("Invalid practice desk identity.")
        snapshot = self._stored_snapshot(db)
        if _digest(snapshot) != meta[0]["digest"]:
            raise InvalidStoreError("The practice desk content digest does not match.")
        _restore(snapshot)  # validates every stored row with the practice model
        log = AuditLog()
        for row in db.execute("SELECT * FROM audit_log ORDER BY sequence"):
            log.entries.append(AuditEntry(row["sequence"], row["actor"], row["action"], row["detail"],
                                          row["previous_hash"], row["entry_hash"]))
        if not log.verify():
            raise InvalidStoreError("The practice audit log hash chain is broken.")

    @property
    def revision(self) -> int:
        return self._ensure_open().execute(
            "SELECT revision FROM practice_meta WHERE singleton=1"
        ).fetchone()[0]

    def load(self) -> PracticeManager:
        """Return a fresh PracticeManager from the last saved state."""
        db = self._ensure_open()
        with self._transaction(write=False):
            snapshot = self._stored_snapshot(db)
        return _restore(snapshot)

    def save(self, manager: PracticeManager, *, actor: str) -> int:
        """Save the whole desk in one transaction and return the new revision."""
        if type(actor) is not str or not actor.strip():
            raise PracticeStoreError("Saving needs a non-empty actor.")
        snapshot = _snapshot(manager)
        content_digest = _digest(snapshot)
        with self._transaction() as db:
            stored = self._stored_snapshot(db)
            if _digest(stored) != db.execute("SELECT digest FROM practice_meta WHERE singleton=1").fetchone()[0]:
                raise InvalidStoreError("The stored practice desk digest does not match.")
            _write_snapshot(db, snapshot)
            current = db.execute("SELECT revision FROM practice_meta WHERE singleton=1").fetchone()[0]
            revision = current + 1
            stamp = _now()
            db.execute(
                "UPDATE practice_meta SET revision=?, digest=?, updated_at=? WHERE singleton=1",
                (revision, content_digest, stamp),
            )
            _append_audit(db, actor.strip(), "save_practice",
                          f"revision {revision} digest {content_digest}")
        return revision

    def audit_entries(self) -> list[dict]:
        return [dict(r) for r in self._ensure_open().execute("SELECT * FROM audit_log ORDER BY sequence")]

    def close(self):
        if self._db is not None:
            self._db.close()
            self._db = None

    def __enter__(self):
        self._ensure_open()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

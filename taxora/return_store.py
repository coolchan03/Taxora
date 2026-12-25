"""Synthetic schema-v2 client files with independent, immutable return versions."""
from __future__ import annotations

from taxora.diagnostics import refuse

from contextlib import contextmanager
import json
import os
import sqlite3
from uuid import uuid4

from . import storage as v1
from .return_identity import (
    canonical_uuid, identity_issues, normalize_identity, relationship_mismatches,
)

StorageError = v1.StorageError
InvalidStoreError = v1.InvalidStoreError
SCHEMA_VERSION = 2
INSTANCE_SCHEME = "taxora-instance-v1"
NATIVE_SCHEME = "taxora-return-v2"
LEGACY_SCHEME = "payload-v1"
FINGERPRINT_SCHEME = "taxora-v1-snapshot/1"

_SCHEMA = {
    "client": v1._SCHEMA["client"],
    "legacy_client": v1._SCHEMA["client"].replace("CREATE TABLE client", "CREATE TABLE legacy_client"),
    "legacy_drafts": v1._SCHEMA["drafts"].replace("CREATE TABLE drafts", "CREATE TABLE legacy_drafts"),
    "legacy_draft_history": v1._SCHEMA["draft_history"].replace(
        "CREATE TABLE draft_history", "CREATE TABLE legacy_draft_history"
    ).replace("REFERENCES drafts", "REFERENCES legacy_drafts"),
    "return_instances": """CREATE TABLE return_instances (
        return_id TEXT PRIMARY KEY,
        client_id TEXT NOT NULL REFERENCES client(client_id),
        tax_year INTEGER NOT NULL CHECK (tax_year >= 2010),
        created_at TEXT NOT NULL,
        provenance_json TEXT NOT NULL,
        correction_return_id TEXT,
        correction_revision INTEGER,
        correction_reason TEXT,
        instance_digest TEXT NOT NULL CHECK (length(instance_digest) = 64),
        FOREIGN KEY (correction_return_id, correction_revision)
            REFERENCES return_versions(return_id, revision),
        CHECK (correction_return_id IS NULL OR correction_return_id != return_id),
        CHECK ((correction_return_id IS NULL AND correction_revision IS NULL AND correction_reason IS NULL)
            OR (correction_return_id IS NOT NULL AND correction_revision > 0 AND correction_reason IS NOT NULL))
    )""",
    "return_versions": """CREATE TABLE return_versions (
        return_id TEXT NOT NULL REFERENCES return_instances(return_id),
        revision INTEGER NOT NULL CHECK (revision > 0),
        identity_json TEXT NOT NULL,
        data_json TEXT NOT NULL,
        digest TEXT NOT NULL CHECK (length(digest) = 64),
        digest_scheme TEXT NOT NULL,
        saved_at TEXT NOT NULL,
        legacy_tax_year INTEGER,
        PRIMARY KEY (return_id, revision),
        FOREIGN KEY (legacy_tax_year, revision)
            REFERENCES legacy_draft_history(tax_year, revision),
        CHECK ((digest_scheme = 'taxora-return-v2' AND legacy_tax_year IS NULL)
            OR (digest_scheme = 'payload-v1' AND legacy_tax_year IS NOT NULL))
    )""",
    "return_heads": """CREATE TABLE return_heads (
        return_id TEXT PRIMARY KEY REFERENCES return_instances(return_id),
        revision INTEGER NOT NULL,
        FOREIGN KEY (return_id, revision) REFERENCES return_versions(return_id, revision)
    )""",
    "migration_records": """CREATE TABLE migration_records (
        singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
        migration_id TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL,
        fingerprint_scheme TEXT NOT NULL,
        source_fingerprint TEXT NOT NULL CHECK (length(source_fingerprint) = 64),
        state TEXT NOT NULL CHECK (state = 'review_candidate')
    )""",
    "legacy_return_map": """CREATE TABLE legacy_return_map (
        tax_year INTEGER PRIMARY KEY REFERENCES legacy_drafts(tax_year),
        return_id TEXT NOT NULL UNIQUE REFERENCES return_instances(return_id),
        migration_id TEXT NOT NULL REFERENCES migration_records(migration_id)
    )""",
}
_TABLE_NAMES = frozenset(_SCHEMA)
for _table in (
    "return_instances", "return_versions", "legacy_client", "legacy_drafts",
    "legacy_draft_history", "legacy_return_map", "migration_records",
):
    for _action in ("update", "delete"):
        _name = f"{_table}_no_{_action}"
        _SCHEMA[_name] = (
            f"CREATE TRIGGER {_name} BEFORE {_action.upper()} ON {_table} "
            "BEGIN SELECT RAISE(ABORT, 'immutable Taxora record'); END"
        )
for _table in ("legacy_client", "legacy_drafts", "legacy_draft_history",
               "legacy_return_map", "migration_records"):
    _name = f"{_table}_no_insert"
    _SCHEMA[_name] = (
        f"CREATE TRIGGER {_name} BEFORE INSERT ON {_table} "
        "BEGIN SELECT RAISE(ABORT, 'sealed legacy archive'); END"
    )

# A replacement insert must not delete and recreate immutable history, even
# when the caller leaves SQLite recursive_triggers disabled.
for _table, _predicate in (
    ("return_instances", "return_id=NEW.return_id"),
    ("return_versions", "return_id=NEW.return_id AND revision=NEW.revision"),
):
    _name = f"{_table}_no_replace"
    _SCHEMA[_name] = (
        f"CREATE TRIGGER {_name} BEFORE INSERT ON {_table} "
        f"WHEN EXISTS (SELECT 1 FROM {_table} WHERE {_predicate}) "
        "BEGIN SELECT RAISE(ABORT, 'immutable Taxora key already exists'); END"
    )


class ReturnVersionConflict(StorageError):
    def __init__(self, return_id, expected_revision, actual_revision):
        self.return_id = return_id
        self.expected_revision = expected_revision
        self.actual_revision = actual_revision
        super().__init__(f"Return {return_id} is at revision {actual_revision}; "
                         f"expected {expected_revision}. Reload before saving.")


def _validate_client(client):
    if (set(client) != {
            "singleton", "client_id", "client_number", "client_code", "display_name",
            "entity_type", "preparer", "reviewer", "synthetic", "created_at", "updated_at"}
            or client["singleton"] != 1 or client["synthetic"] != 1):
        raise refuse('Client file', 'Return file', "Invalid synthetic permanent client.", 'Use a valid synthetic client file; schema v2 accepts synthetic development data only.')
    canonical_uuid(client["client_id"], "client_id")
    for field in ("client_number", "client_code", "display_name", "entity_type"):
        v1._text(client[field], field)
    for field in ("preparer", "reviewer"):
        v1._text(client[field], field, required=False)
    v1._timestamp(client["created_at"])
    v1._timestamp(client["updated_at"])


def _insert(db, table, record):
    if table not in _TABLE_NAMES:
        raise refuse('Client file', 'Return file', "Unexpected Taxora table.", 'Correct the value named in the message, then try again.')
    columns = tuple(record)
    allowed = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
    if not set(columns) <= allowed:
        raise refuse('Client file', 'Return file', "Unexpected Taxora columns.", 'Correct the value named in the message, then try again.')
    names = ",".join(columns)
    parameters = ",".join("?" for _ in columns)
    db.execute(f"INSERT INTO {table} ({names}) VALUES ({parameters})",
               tuple(record[column] for column in columns))


def _instance_digest(record):
    return v1._canonical({
        "scheme": INSTANCE_SCHEME,
        "record": {key: value for key, value in record.items() if key != "instance_digest"},
    })[1]


def _new_instance(client_id, year, provenance, correction_of=None):
    canonical_uuid(client_id, "client_id")
    v1._year(year)
    if type(provenance) is not dict or not provenance:
        raise refuse('Client file', 'Return identity', "Creation requires explicit provenance.", 'Correct the return identity or relationship field named in the message.')
    encoded, _ = v1._canonical(provenance)
    correction = {"return_id": None, "revision": None, "reason": None}
    if correction_of is not None:
        if type(correction_of) is not dict or set(correction_of) != set(correction):
            raise refuse('Client file', 'Revision', "Correction requires return_id, revision and reason.", 'Use a positive revision number from the revision list.')
        canonical_uuid(correction_of["return_id"])
        v1._revision(correction_of["revision"])
        if correction_of["revision"] == 0:
            raise refuse('Client file', 'Revision', "Correction revision must be positive.", 'Use a positive revision number from the revision list.')
        v1._text(correction_of["reason"], "correction reason")
        correction = dict(correction_of)
    record = {
        "return_id": str(uuid4()), "client_id": client_id, "tax_year": year,
        "created_at": v1._now(), "provenance_json": encoded,
        "correction_return_id": correction["return_id"],
        "correction_revision": correction["revision"],
        "correction_reason": correction["reason"],
    }
    record["instance_digest"] = _instance_digest(record)
    return record


def _native_digest(instance, revision, identity, data, saved_at):
    return v1._canonical({
        "scheme": NATIVE_SCHEME, "instance_digest": instance["instance_digest"],
        "client_id": instance["client_id"], "return_id": instance["return_id"],
        "revision": revision, "identity": identity, "data": data, "saved_at": saved_at,
    })[1]


def _fingerprint(snapshot):
    return v1._canonical({"scheme": FINGERPRINT_SCHEME, "snapshot": snapshot})[1]


def _archive_snapshot(db):
    return {
        "client": [dict(r) for r in db.execute("SELECT * FROM legacy_client ORDER BY singleton")],
        "drafts": [dict(r) for r in db.execute("SELECT * FROM legacy_drafts ORDER BY tax_year")],
        "history": [dict(r) for r in db.execute(
            "SELECT * FROM legacy_draft_history ORDER BY tax_year,revision")],
    }


def _initialize(db, client, *, legacy_snapshot=None):
    """Initialize one new empty database, sealing any supplied legacy archive."""
    _validate_client(client)
    if db.in_transaction:
        raise StorageError("Initialization requires an idle connection.")
    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute(f"PRAGMA application_id={v1.APPLICATION_ID}")
        db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
        for name, statement in _SCHEMA.items():
            if name in _TABLE_NAMES:
                db.execute(statement)
        _insert(db, "client", client)
        if legacy_snapshot is not None:
            if legacy_snapshot["client"] != [client]:
                raise refuse('Client file', 'Return file', "Migration client metadata differs from its source snapshot.", 'Check the client file or client details named in the message.')
            migration_id = str(uuid4())
            _insert(db, "migration_records", {
                "singleton": 1, "migration_id": migration_id, "created_at": v1._now(),
                "fingerprint_scheme": FINGERPRINT_SCHEME,
                "source_fingerprint": _fingerprint(legacy_snapshot), "state": "review_candidate",
            })
            for key, table in (("client", "legacy_client"), ("drafts", "legacy_drafts"),
                               ("history", "legacy_draft_history")):
                for row in legacy_snapshot[key]:
                    _insert(db, table, row)
            for draft in legacy_snapshot["drafts"]:
                year = draft["tax_year"]
                instance = _new_instance(client["client_id"], year, {
                    "source": "legacy-v1-migration", "migration_id": migration_id,
                    "tax_year": year, "requires_review": True,
                })
                _insert(db, "return_instances", instance)
                _insert(db, "legacy_return_map", {
                    "tax_year": year, "return_id": instance["return_id"],
                    "migration_id": migration_id,
                })
                identity_json = v1._canonical(normalize_identity({"tax_year": year}))[0]
                for row in legacy_snapshot["history"]:
                    if row["tax_year"] == year:
                        _insert(db, "return_versions", {
                            "return_id": instance["return_id"], "revision": row["revision"],
                            "identity_json": identity_json, "data_json": row["data_json"],
                            "digest": row["digest"], "digest_scheme": LEGACY_SCHEME,
                            "saved_at": row["saved_at"], "legacy_tax_year": year,
                        })
                _insert(db, "return_heads", {
                    "return_id": instance["return_id"], "revision": draft["revision"],
                })
            if _archive_snapshot(db) != legacy_snapshot:
                raise InvalidStoreError("Legacy archive is not an exact copy.")
        for name, statement in _SCHEMA.items():
            if name not in _TABLE_NAMES:
                db.execute(statement)
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise


def _validate_transition(previous, identity, tax_year):
    if identity["tax_year"] != tax_year:
        raise refuse('Client file', 'Tax year', "Changing tax year requires a separate correction instance.", 'Use a supported tax year.')
    if previous is not None:
        if previous["confirmed"] and identity != previous:
            raise refuse('Client file', 'Return identity', "Confirmed identity requires a separate correction instance.", 'Correct the return identity or relationship field named in the message.')
        if (previous["filing_kind"] != "unknown"
                and identity["filing_kind"] != previous["filing_kind"]):
            raise refuse('Client file', 'Return identity', "A different filing kind requires a separate return instance.", 'Correct the return identity or relationship field named in the message.')


def _assert_acyclic(edges):
    nodes = set(edges)
    for targets in edges.values():
        nodes.update(targets)
    incoming = {node: 0 for node in nodes}
    for targets in edges.values():
        for target in targets:
            incoming[target] += 1
    ready = [node for node in nodes if incoming[node] == 0]
    visited = 0
    while ready:
        node = ready.pop()
        visited += 1
        for target in edges.get(node, ()):
            incoming[target] -= 1
            if incoming[target] == 0:
                ready.append(target)
    if visited != len(nodes):
        raise refuse('Client file', 'Return identity', "Return relationships cannot contain cycles.", 'Use only JSON object keys, lists, text, integers, booleans, null and decimal strings.')

class ReturnStore:
    """An opt-in synthetic client provider. The v1 native UI does not open it."""

    def __init__(self, path):
        self.path = v1._path(path)
        self._db = None
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        try:
            self._db = v1._connection(self.path)
            with self._transaction(write=False):
                self._validate()
            v1._configure(self._db)
        except BaseException as error:
            self.close()
            code = getattr(error, "sqlite_errorcode", 0) & 0xFF
            if (isinstance(error, sqlite3.DatabaseError)
                    and code in (sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB)):
                raise InvalidStoreError("Malformed .taxora return file.") from error
            raise

    @classmethod
    def create(cls, path, *, client_number, client_code, display_name,
               entity_type, synthetic=True):
        if synthetic is not True:
            raise refuse('Client file', 'Return file', "Schema v2 is restricted to synthetic development data.", 'Use a valid synthetic client file; schema v2 accepts synthetic development data only.')
        stamp = v1._now()
        client = {
            "singleton": 1, "client_id": str(uuid4()), "client_number": client_number,
            "client_code": client_code, "display_name": display_name,
            "entity_type": entity_type, "preparer": "", "reviewer": "", "synthetic": 1,
            "created_at": stamp, "updated_at": stamp,
        }
        _validate_client(client)
        return _create_file(path, client)

    def _ensure_open(self):
        if self._db is None:
            raise StorageError("The return store is closed.")
        return self._db

    @contextmanager
    def _transaction(self, *, write=True):
        db = self._ensure_open()
        if db.in_transaction:
            raise StorageError("Nested return transactions are not supported.")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        try:
            yield db
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise

    @property
    def client(self):
        row = self._ensure_open().execute("SELECT * FROM client WHERE singleton=1").fetchone()
        if row is None:
            raise InvalidStoreError("The permanent client identity is missing.")
        result = dict(row)
        _validate_client(result)
        result.pop("singleton")
        result["synthetic"] = bool(result["synthetic"])
        return result

    def _instance(self, return_id):
        row = self._ensure_open().execute(
            "SELECT * FROM return_instances WHERE return_id=?", (return_id,)).fetchone()
        if row is None:
            return None
        item = dict(row)
        canonical_uuid(item["return_id"])
        canonical_uuid(item["client_id"], "client_id")
        v1._year(item["tax_year"])
        v1._timestamp(item["created_at"])
        provenance = json.loads(item["provenance_json"])
        if (type(provenance) is not dict or not provenance
                or v1._canonical(provenance)[0] != item["provenance_json"]
                or _instance_digest(item) != item["instance_digest"]):
            raise InvalidStoreError("Invalid immutable return creation record.")
        target = item["correction_return_id"]
        revision = item["correction_revision"]
        reason = item["correction_reason"]
        if target is None:
            if revision is not None or reason is not None:
                raise InvalidStoreError("Incomplete correction anchor.")
        else:
            canonical_uuid(target)
            v1._revision(revision)
            v1._text(reason, "correction reason")
            if target == return_id or revision == 0 or self._ensure_open().execute(
                    "SELECT 1 FROM return_versions WHERE return_id=? AND revision=?",
                    (target, revision)).fetchone() is None:
                raise InvalidStoreError("Invalid correction anchor.")
        if item["client_id"] != self.client["client_id"]:
            raise InvalidStoreError("Return belongs to another permanent client.")
        return item

    def _relationship_issues(self, return_id, identity):
        issues = identity_issues(identity)
        target_id = identity["related_return_id"]
        revision = identity["related_revision"]
        if target_id is None:
            return issues
        if target_id == return_id:
            raise refuse('Client file', 'Return', "A return cannot relate to itself.", 'Correct the value named in the message, then try again.')
        db = self._ensure_open()
        if db.execute("SELECT 1 FROM return_instances WHERE return_id=?", (target_id,)).fetchone() is None:
            raise refuse('Client file', 'Return identity', "Related return is absent from this client file.", 'Correct the return identity or relationship field named in the message.')
        if revision is not None:
            target = db.execute(
                "SELECT identity_json FROM return_versions WHERE return_id=? AND revision=?",
                (target_id, revision)).fetchone()
            if target is None:
                raise refuse('Client file', 'Revision', "Related revision does not exist.", 'Use a positive revision number from the revision list.')
            target_identity = normalize_identity(json.loads(target["identity_json"]))
            conflicts = relationship_mismatches(identity, target_identity)
            issues.extend("related_scope_conflict:" + field for field in conflicts)
            if identity_issues(target_identity):
                issues.append("related_identity_unresolved")
        if identity["confirmed"] and issues:
            raise refuse('Client file', 'Return identity', "Related identity requires review before confirmation.", 'Correct the return identity or relationship field named in the message.')
        return issues

    def _edges(self):
        db = self._ensure_open()
        edges = {row["return_id"]: set() for row in db.execute("SELECT return_id FROM return_instances")}
        for row in db.execute(
                "SELECT return_id,correction_return_id FROM return_instances "
                "WHERE correction_return_id IS NOT NULL"):
            edges[row["return_id"]].add(row["correction_return_id"])
        for row in db.execute("SELECT return_id,identity_json FROM return_versions"):
            identity = normalize_identity(json.loads(row["identity_json"]))
            if identity["related_return_id"] is not None:
                edges[row["return_id"]].add(identity["related_return_id"])
        return edges

    def _check_new_links(self, return_id, identity, correction_id=None):
        issues = self._relationship_issues(return_id, identity)
        edges = self._edges()
        targets = edges.setdefault(return_id, set())
        if identity["related_return_id"] is not None:
            targets.add(identity["related_return_id"])
        if correction_id is not None:
            targets.add(correction_id)
        _assert_acyclic(edges)
        return issues

    def _decode(self, row):
        item = dict(row)
        instance = self._instance(item["return_id"])
        if instance is None:
            raise InvalidStoreError("Version has no permanent return identity.")
        v1._revision(item["revision"])
        if item["revision"] == 0:
            raise InvalidStoreError("Return revisions start at one.")
        v1._timestamp(item["saved_at"])
        identity = normalize_identity(json.loads(item["identity_json"]))
        if (v1._canonical(identity)[0] != item["identity_json"]
                or identity["tax_year"] != instance["tax_year"]):
            raise InvalidStoreError("Version identity encoding or year is inconsistent.")
        data = json.loads(item["data_json"])
        encoded, payload_digest = v1._canonical(data)
        if encoded != item["data_json"]:
            raise InvalidStoreError("Return payload is not exact canonical JSON.")
        if item["digest_scheme"] == NATIVE_SCHEME:
            if (item["legacy_tax_year"] is not None or item["digest"] != _native_digest(
                    instance, item["revision"], identity, data, item["saved_at"])):
                raise InvalidStoreError("Native return digest does not match its version.")
        elif item["digest_scheme"] == LEGACY_SCHEME:
            year = item["legacy_tax_year"]
            mapping = self._ensure_open().execute(
                "SELECT return_id FROM legacy_return_map WHERE tax_year=?", (year,)).fetchone()
            legacy = self._ensure_open().execute(
                "SELECT * FROM legacy_draft_history WHERE tax_year=? AND revision=?",
                (year, item["revision"])).fetchone()
            if (year != instance["tax_year"] or mapping is None
                    or mapping["return_id"] != item["return_id"] or legacy is None
                    or identity != normalize_identity({"tax_year": year})
                    or item["digest"] != payload_digest):
                raise InvalidStoreError("Legacy version is not bound to its original annual slot.")
            for field in ("data_json", "digest", "saved_at", "revision"):
                if item[field] != legacy[field]:
                    raise InvalidStoreError("Legacy version differs from the retained original.")
        else:
            raise InvalidStoreError("Unsupported return digest definition.")
        correction = None
        if instance["correction_return_id"] is not None:
            correction = {
                "return_id": instance["correction_return_id"],
                "revision": instance["correction_revision"],
                "reason": instance["correction_reason"],
            }
        return {
            "return_id": item["return_id"], "client_id": instance["client_id"],
            "revision": item["revision"], "identity": identity, "data": data,
            "digest": item["digest"], "digest_scheme": item["digest_scheme"],
            "saved_at": item["saved_at"], "instance_digest": instance["instance_digest"],
            "creation": {"created_at": instance["created_at"],
                         "provenance": json.loads(instance["provenance_json"]),
                         "correction_of": correction},
            "identity_issues": self._relationship_issues(item["return_id"], identity),
        }

    def _get(self, return_id, revision=None):
        db = self._ensure_open()
        if revision is None:
            row = db.execute(
                "SELECT v.* FROM return_versions v JOIN return_heads h "
                "ON h.return_id=v.return_id AND h.revision=v.revision WHERE h.return_id=?",
                (return_id,)).fetchone()
        else:
            row = db.execute(
                "SELECT * FROM return_versions WHERE return_id=? AND revision=?",
                (return_id, revision)).fetchone()
        return self._decode(row) if row is not None else None

    def get_return(self, return_id, revision=None):
        canonical_uuid(return_id)
        if revision is not None:
            v1._revision(revision)
            if revision == 0:
                raise refuse('Client file', 'Revision', "Stored return revisions start at one.", 'Use a positive revision number from the revision list.')
        with self._transaction(write=False):
            return self._get(return_id, revision)

    def history(self, return_id):
        canonical_uuid(return_id)
        with self._transaction(write=False) as db:
            rows = db.execute(
                "SELECT * FROM return_versions WHERE return_id=? ORDER BY revision",
                (return_id,)).fetchall()
            return [self._decode(row) for row in rows]

    def list_returns(self, tax_year=None):
        if tax_year is not None:
            v1._year(tax_year)
        with self._transaction(write=False) as db:
            if tax_year is None:
                rows = db.execute(
                    "SELECT return_id FROM return_instances ORDER BY tax_year,return_id").fetchall()
            else:
                rows = db.execute(
                    "SELECT return_id FROM return_instances WHERE tax_year=? ORDER BY return_id",
                    (tax_year,)).fetchall()
            return [self._get(row["return_id"]) for row in rows]

    def _write_version(self, instance, revision, identity, data):
        v1._revision(revision)
        if revision == 0:
            raise refuse('Client file', 'Revision', "Stored return revisions start at one.", 'Use a positive revision number from the revision list.')
        identity_json = v1._canonical(identity)[0]
        data_json = v1._canonical(data)[0]
        saved_at = v1._now()
        _insert(self._ensure_open(), "return_versions", {
            "return_id": instance["return_id"], "revision": revision,
            "identity_json": identity_json, "data_json": data_json,
            "digest": _native_digest(instance, revision, identity, data, saved_at),
            "digest_scheme": NATIVE_SCHEME, "saved_at": saved_at, "legacy_tax_year": None,
        })

    def create_return(self, identity, data, *, provenance, correction_of=None):
        identity = normalize_identity(identity)
        v1._canonical(data)
        instance = _new_instance(self.client["client_id"], identity["tax_year"],
                                 provenance, correction_of)
        with self._transaction() as db:
            if correction_of is not None:
                target = self._get(correction_of["return_id"], correction_of["revision"])
                if target is None:
                    raise refuse('Client file', 'Revision', "Correction target revision is absent from this client file.", 'Use a positive revision number from the revision list.')
            self._check_new_links(instance["return_id"], identity, instance["correction_return_id"])
            _insert(db, "return_instances", instance)
            self._write_version(instance, 1, identity, data)
            _insert(db, "return_heads", {"return_id": instance["return_id"], "revision": 1})
            return self._get(instance["return_id"])

    def save_return(self, return_id, data, *, expected_revision, identity=None):
        canonical_uuid(return_id)
        expected = v1._revision(expected_revision)
        v1._canonical(data)
        if identity is not None:
            identity = normalize_identity(identity)
        with self._transaction() as db:
            current = self._get(return_id)
            if current is None:
                raise KeyError("Return does not exist in this client file.")
            if current["revision"] != expected:
                raise ReturnVersionConflict(return_id, expected, current["revision"])
            proposed = current["identity"] if identity is None else identity
            instance = self._instance(return_id)
            _validate_transition(current["identity"], proposed, instance["tax_year"])
            self._check_new_links(return_id, proposed)
            revision = expected + 1
            self._write_version(instance, revision, proposed, data)
            updated = db.execute(
                "UPDATE return_heads SET revision=? WHERE return_id=? AND revision=?",
                (revision, return_id, expected))
            if updated.rowcount != 1:
                raise StorageError("Return head changed during the transaction.")
            return self._get(return_id)

    def _validate(self):
        try:
            self._validate_contents()
        except InvalidStoreError:
            raise
        except (ValueError, TypeError, KeyError, RecursionError, OverflowError) as error:
            raise InvalidStoreError("Invalid or inconsistent versioned return file.") from error

    def _validate_contents(self):
        db = self._ensure_open()
        if (db.execute("PRAGMA application_id").fetchone()[0] != v1.APPLICATION_ID
                or db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION):
            raise InvalidStoreError("The file is not supported Taxora schema v2.")
        objects = db.execute(
            "SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall()
        actual = {row["name"]: row for row in objects}
        if len(objects) != len(_SCHEMA) or set(actual) != set(_SCHEMA):
            raise InvalidStoreError("Unexpected or incomplete return schema.")
        for name, statement in _SCHEMA.items():
            kind = "table" if name in _TABLE_NAMES else "trigger"
            if (actual[name]["type"] != kind
                    or "".join(actual[name]["sql"].split()) != "".join(statement.split())):
                raise InvalidStoreError("Return schema definitions do not match version 2.")
        if [row[0] for row in db.execute("PRAGMA quick_check")] != ["ok"]:
            raise InvalidStoreError("SQLite integrity check failed.")
        if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise InvalidStoreError("Broken return or legacy reference.")
        clients = db.execute("SELECT * FROM client").fetchall()
        if len(clients) != 1:
            raise InvalidStoreError("The file must contain exactly one permanent client.")
        _validate_client(dict(clients[0]))
        instances = db.execute("SELECT return_id FROM return_instances").fetchall()
        heads = db.execute("SELECT return_id,revision FROM return_heads").fetchall()
        if {row["return_id"] for row in instances} != {row["return_id"] for row in heads}:
            raise InvalidStoreError("Return instances and current heads disagree.")
        for row in instances:
            instance = self._instance(row["return_id"])
            versions = db.execute(
                "SELECT * FROM return_versions WHERE return_id=? ORDER BY revision",
                (row["return_id"],)).fetchall()
            head = db.execute("SELECT revision FROM return_heads WHERE return_id=?",
                              (row["return_id"],)).fetchone()[0]
            if not versions or head != len(versions):
                raise InvalidStoreError("Return head does not identify the latest version.")
            previous = None
            native_seen = False
            for expected, version in enumerate(versions, 1):
                if version["revision"] != expected:
                    raise InvalidStoreError("Return revision history is not contiguous.")
                snapshot = self._decode(version)
                _validate_transition(previous, snapshot["identity"], instance["tax_year"])
                if version["digest_scheme"] == NATIVE_SCHEME:
                    native_seen = True
                elif native_seen:
                    raise InvalidStoreError("Legacy versions cannot follow native versions.")
                previous = snapshot["identity"]
        _assert_acyclic(self._edges())
        self._validate_legacy()

    def _validate_legacy(self):
        db = self._ensure_open()
        snapshot = _archive_snapshot(db)
        records = db.execute("SELECT * FROM migration_records").fetchall()
        mappings = db.execute("SELECT * FROM legacy_return_map ORDER BY tax_year").fetchall()
        if not records:
            if any(snapshot.values()) or mappings or db.execute(
                    "SELECT 1 FROM return_versions WHERE digest_scheme=?", (LEGACY_SCHEME,)).fetchone():
                raise InvalidStoreError("Legacy rows have no migration identity.")
            return
        if len(records) != 1 or len(snapshot["client"]) != 1:
            raise InvalidStoreError("Invalid migration archive identity.")
        record = dict(records[0])
        canonical_uuid(record["migration_id"], "migration_id")
        v1._timestamp(record["created_at"])
        if (record["singleton"] != 1 or record["state"] != "review_candidate"
                or record["fingerprint_scheme"] != FINGERPRINT_SCHEME
                or record["source_fingerprint"] != _fingerprint(snapshot)):
            raise InvalidStoreError("Legacy archive fingerprint does not match its snapshot.")
        _validate_client(snapshot["client"][0])
        if (snapshot["client"][0]["client_id"] != self.client["client_id"]
                or snapshot["client"][0]["client_number"] != self.client["client_number"]):
            raise InvalidStoreError("Migration changed the permanent client identity.")
        by_year = {row["tax_year"]: row for row in mappings}
        if set(by_year) != {row["tax_year"] for row in snapshot["drafts"]}:
            raise InvalidStoreError("Legacy annual slots do not have unique mappings.")
        for draft in snapshot["drafts"]:
            current = v1._snapshot(draft)
            year = draft["tax_year"]
            mapping = by_year[year]
            if mapping["migration_id"] != record["migration_id"]:
                raise InvalidStoreError("Legacy mapping has the wrong migration identity.")
            history = [row for row in snapshot["history"] if row["tax_year"] == year]
            if len(history) != current["revision"]:
                raise InvalidStoreError("Legacy history has a missing or extra revision.")
            for expected, original in enumerate(history, 1):
                validated = v1._snapshot(original)
                if validated["revision"] != expected:
                    raise InvalidStoreError("Legacy history is not contiguous.")
                migrated = self._get(mapping["return_id"], expected)
                if migrated is None or migrated["digest_scheme"] != LEGACY_SCHEME:
                    raise InvalidStoreError("The full legacy history must be the initial prefix.")
            if not history or v1._snapshot(history[-1]) != current:
                raise InvalidStoreError("Legacy head differs from its last history row.")
            instance = self._instance(mapping["return_id"])
            provenance = json.loads(instance["provenance_json"])
            if (instance["tax_year"] != year or instance["correction_return_id"] is not None
                    or provenance != {"source": "legacy-v1-migration",
                                      "migration_id": record["migration_id"],
                                      "tax_year": year, "requires_review": True}):
                raise InvalidStoreError("Legacy return creation provenance is inconsistent.")

    def backup(self, destination):
        db = self._ensure_open()
        destination = v1._path(destination)
        descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(descriptor)
        target = None
        try:
            target = v1._connection(destination)
            v1._configure(target)
            db.backup(target)
            target.close()
            target = None
            with ReturnStore(destination):
                pass
            with destination.open("r+b") as stream:
                os.fsync(stream.fileno())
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


def _create_file(path, client, *, legacy_snapshot=None):
    destination = v1._path(path)
    _validate_client(client)
    descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(descriptor)
    db = None
    try:
        db = v1._connection(destination)
        v1._configure(db)
        _initialize(db, client, legacy_snapshot=legacy_snapshot)
        db.close()
        db = None
        result = ReturnStore(destination)
        try:
            with destination.open("r+b") as stream:
                os.fsync(stream.fileno())
            return result
        except BaseException:
            result.close()
            raise
    except BaseException:
        if db is not None:
            db.close()
        destination.unlink(missing_ok=True)
        raise

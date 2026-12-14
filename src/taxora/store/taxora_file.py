"""The ``.taxora`` client file.

One SQLite file per client or entity, holding every tax year. Properties:

* **Transactional** — every save is one ``BEGIN IMMEDIATE`` transaction with
  a rollback journal and ``synchronous=FULL``, so a crash leaves either the
  old or the new state, and the file stays a single file when closed.
* **Version history** — records are append-only; each save adds a version
  linked into a SHA-256 hash chain, so silent edits are detectable.
* **Autosave drafts** — work in progress is kept separately from committed
  versions and offered back after a crash.
* **Backups** — consistent online copies to an external folder, verified
  after writing.
* **Encryption by default** — see :mod:`taxora.store.crypto`.
"""

from __future__ import annotations

import hashlib
import os
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from ..clients import EntityType, is_client_id, normalize_client_code
from . import codec
from .crypto import SCRYPT_DEFAULTS, CryptoError, KeyProvider, Sealer, password_kek, unwrap_key, wrap_key

__all__ = ["TaxoraFile", "StoreError", "VersionInfo", "Draft", "FORMAT_VERSION", "record_key"]

FORMAT_VERSION = 1
_KIND = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_KEY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_./-]{0,127}$")
_GENESIS = "0" * 64

_SCHEMA = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value BLOB NOT NULL);
CREATE TABLE records (
    kind TEXT NOT NULL,
    key TEXT NOT NULL,
    version INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    author TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    payload BLOB NOT NULL,
    prev_hash TEXT NOT NULL,
    chain_hash TEXT NOT NULL,
    PRIMARY KEY (kind, key, version)
);
CREATE TABLE drafts (
    kind TEXT NOT NULL,
    key TEXT NOT NULL,
    base_version INTEGER NOT NULL,
    updated_at TEXT NOT NULL,
    payload BLOB NOT NULL,
    PRIMARY KEY (kind, key)
);
CREATE TRIGGER records_no_update BEFORE UPDATE ON records BEGIN SELECT RAISE(ABORT, 'records are append-only'); END;
CREATE TRIGGER records_no_delete BEFORE DELETE ON records BEGIN SELECT RAISE(ABORT, 'records are append-only'); END;
"""

# Additive tables, created on create and on open of files made before they existed.
_ADDITIVE = """
CREATE TABLE IF NOT EXISTS blobs (sha256 TEXT PRIMARY KEY, size INTEGER NOT NULL, data BLOB NOT NULL);
"""


class StoreError(RuntimeError):
    pass


@dataclass(frozen=True)
class VersionInfo:
    kind: str
    key: str
    version: int
    created_at: str
    author: str
    note: str


@dataclass(frozen=True)
class Draft:
    kind: str
    key: str
    base_version: int
    updated_at: str


def record_key(tax_year: int, return_type: str) -> str:
    """Conventional key for a return, e.g. ``record_key(2023, "1065")`` → ``"2023/1065"``."""
    from ..years import validate_tax_year

    validate_tax_year(tax_year)
    return f"{tax_year}/{return_type}"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _check_kind_key(kind: str, key: str) -> None:
    if not _KIND.match(kind or ""):
        raise StoreError(f"invalid record kind {kind!r}")
    if not _KEY.match(key or "") or ".." in key:
        raise StoreError(f"invalid record key {key!r}")


def _chain(prev: str, kind: str, key: str, version: int, created_at: str, author: str, note: str, payload: bytes) -> str:
    h = hashlib.sha256()
    for part in (prev, kind, key, str(version), created_at, author, note):
        h.update(part.encode("utf-8"))
        h.update(b"\x00")
    h.update(hashlib.sha256(payload).digest())
    return h.hexdigest()


def _connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path), isolation_level=None, timeout=10)
    conn.execute("PRAGMA journal_mode=DELETE")
    conn.execute("PRAGMA synchronous=FULL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


class TaxoraFile:
    SUFFIX = ".taxora"

    def __init__(self, path: Path, conn: sqlite3.Connection, sealer: Sealer, client_id: str) -> None:
        self.path = path
        self._conn = conn
        self._sealer = sealer
        self.client_id = client_id

    # ------------------------------------------------------------------ open
    @classmethod
    def create(cls, path: str | os.PathLike, *, client_id: str, client_code: str, entity_type: EntityType | str,
               key_provider: KeyProvider | None = None, password: str | None = None,
               encrypt: bool = True) -> "TaxoraFile":
        path = Path(path)
        if path.suffix != cls.SUFFIX:
            raise StoreError(f"client files must end in {cls.SUFFIX}")
        if path.exists():
            raise StoreError(f"{path} already exists")
        if not is_client_id(client_id):
            raise StoreError("client_id must be a permanent ULID")
        entity_type = EntityType(entity_type)
        client_code = normalize_client_code(client_code)
        if encrypt and key_provider is None and not password:
            raise StoreError("encryption is on by default: pass a key_provider or a password (or encrypt=False explicitly)")

        meta: dict[str, bytes] = {
            "format_version": str(FORMAT_VERSION).encode(),
            "client_id": client_id.encode(),
            "client_code": client_code.encode(),
            "entity_type": entity_type.value.encode(),
            "created_at": _now().encode(),
        }
        data_key = None
        if encrypt:
            data_key = os.urandom(32)
            aad = cls._wrap_aad(client_id)
            if password:
                salt = os.urandom(16)
                kek = password_kek(password, salt, **SCRYPT_DEFAULTS)
                meta.update({"kek_kind": b"password", "kdf_salt": salt,
                             "kdf_params": f"{SCRYPT_DEFAULTS['n']},{SCRYPT_DEFAULTS['r']},{SCRYPT_DEFAULTS['p']}".encode()})
            else:
                kek = key_provider.kek()
                meta.update({"kek_kind": b"provider", "kek_id": key_provider.key_id.encode()})
            meta["wrapped_key"] = wrap_key(kek, data_key, aad)
            meta["encryption"] = b"aes-256-gcm"
        else:
            meta["encryption"] = b"none"

        tmp = path.with_name(path.name + ".creating")
        if tmp.exists():
            tmp.unlink()
        conn = _connect(tmp)
        try:
            conn.executescript("BEGIN;" + _SCHEMA + _ADDITIVE + "COMMIT;")
            with _txn(conn):
                conn.executemany("INSERT INTO meta(key, value) VALUES (?, ?)", list(meta.items()))
            conn.close()
            os.replace(tmp, path)  # the file appears only once complete
        except BaseException:
            conn.close()
            if tmp.exists():
                tmp.unlink()
            raise
        return cls(path, _connect(path), Sealer(data_key), client_id)

    @classmethod
    def open(cls, path: str | os.PathLike, *, key_provider: KeyProvider | None = None,
             password: str | None = None) -> "TaxoraFile":
        path = Path(path)
        if not path.exists():
            raise StoreError(f"{path} does not exist")
        conn = _connect(path)
        try:
            meta = dict(conn.execute("SELECT key, value FROM meta").fetchall())
        except sqlite3.DatabaseError as exc:
            conn.close()
            raise StoreError(f"{path} is not a readable .taxora file: {exc}") from exc
        if int(meta.get("format_version", b"0")) != FORMAT_VERSION:
            conn.close()
            raise StoreError("unsupported .taxora format version")
        client_id = meta["client_id"].decode()
        data_key = None
        if meta.get("encryption") == b"aes-256-gcm":
            aad = cls._wrap_aad(client_id)
            if meta["kek_kind"] == b"password":
                if not password:
                    conn.close()
                    raise StoreError("this client file is protected by a password")
                n, r, p = (int(x) for x in meta["kdf_params"].decode().split(","))
                kek = password_kek(password, meta["kdf_salt"], n, r, p)
            else:
                if key_provider is None:
                    conn.close()
                    raise StoreError("this client file needs its key provider")
                kek = key_provider.kek()
            try:
                data_key = unwrap_key(kek, meta["wrapped_key"], aad)
            except CryptoError as exc:
                conn.close()
                raise StoreError(str(exc)) from exc
        conn.executescript("BEGIN;" + _ADDITIVE + "COMMIT;")
        return cls(path, conn, Sealer(data_key), client_id)

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "TaxoraFile":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    @staticmethod
    def _wrap_aad(client_id: str) -> bytes:
        return f"taxora-key|{client_id}".encode()

    def _aad(self, table: str, kind: str, key: str, version: int) -> bytes:
        return f"{self.client_id}|{table}|{kind}|{key}|{version}".encode()

    @property
    def encrypted(self) -> bool:
        return self._sealer.encrypted

    def meta(self, key: str) -> str | None:
        row = self._conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return None if row is None else (row[0].decode() if isinstance(row[0], bytes) else row[0])

    # --------------------------------------------------------------- records
    def latest_version(self, kind: str, key: str) -> int:
        row = self._conn.execute("SELECT MAX(version) FROM records WHERE kind=? AND key=?", (kind, key)).fetchone()
        return row[0] or 0

    def save(self, kind: str, key: str, payload: Any, *, author: str, note: str = "",
             expected_version: int | None = None) -> int:
        """Commit a new version. ``expected_version`` guards against overwriting
        concurrent work: the save fails if someone else saved in between."""
        _check_kind_key(kind, key)
        if not author.strip():
            raise StoreError("author required")
        plaintext = codec.dumps(payload)
        with _txn(self._conn):
            current = self.latest_version(kind, key)
            if expected_version is not None and expected_version != current:
                raise StoreError(f"{kind}/{key} changed since version {expected_version} (now {current}); reload before saving")
            version = current + 1
            prev = self._last_chain_hash()
            created = _now()
            blob = self._sealer.seal(plaintext, self._aad("records", kind, key, version))
            chain = _chain(prev, kind, key, version, created, author, note, blob)
            self._conn.execute(
                "INSERT INTO records(kind,key,version,created_at,author,note,payload,prev_hash,chain_hash)"
                " VALUES (?,?,?,?,?,?,?,?,?)",
                (kind, key, version, created, author, note, blob, prev, chain),
            )
            self._conn.execute("DELETE FROM drafts WHERE kind=? AND key=?", (kind, key))
        return version

    def load(self, kind: str, key: str, version: int | None = None) -> Any:
        _check_kind_key(kind, key)
        if version is None:
            version = self.latest_version(kind, key)
        row = self._conn.execute("SELECT payload FROM records WHERE kind=? AND key=? AND version=?",
                                 (kind, key, version)).fetchone()
        if row is None:
            raise KeyError(f"{kind}/{key} v{version}")
        return codec.loads(self._open_blob(row[0], "records", kind, key, version))

    def history(self, kind: str, key: str) -> list[VersionInfo]:
        rows = self._conn.execute(
            "SELECT kind,key,version,created_at,author,note FROM records WHERE kind=? AND key=? ORDER BY version",
            (kind, key)).fetchall()
        return [VersionInfo(*r) for r in rows]

    def keys(self, kind: str) -> list[str]:
        return [r[0] for r in self._conn.execute("SELECT DISTINCT key FROM records WHERE kind=? ORDER BY key", (kind,))]

    def _last_chain_hash(self) -> str:
        row = self._conn.execute("SELECT chain_hash FROM records ORDER BY rowid DESC LIMIT 1").fetchone()
        return row[0] if row else _GENESIS

    def _open_blob(self, blob: bytes, table: str, kind: str, key: str, version: int) -> bytes:
        try:
            return self._sealer.open(blob, self._aad(table, kind, key, version))
        except CryptoError as exc:
            raise StoreError(f"{kind}/{key} v{version}: {exc}") from exc

    # ----------------------------------------------------------------- blobs
    def put_blob(self, data: bytes) -> tuple[str, bool]:
        """Store bytes content-addressed by SHA-256. Returns (sha256, created).
        Blobs are encrypted like records and are never modified."""
        digest = hashlib.sha256(data).hexdigest()
        with _txn(self._conn):
            if self._conn.execute("SELECT 1 FROM blobs WHERE sha256=?", (digest,)).fetchone():
                return digest, False
            sealed = self._sealer.seal(data, f"{self.client_id}|blobs|{digest}".encode())
            self._conn.execute("INSERT INTO blobs(sha256,size,data) VALUES (?,?,?)", (digest, len(data), sealed))
        return digest, True

    def get_blob(self, digest: str) -> bytes:
        row = self._conn.execute("SELECT data FROM blobs WHERE sha256=?", (digest,)).fetchone()
        if row is None:
            raise KeyError(f"blob {digest}")
        try:
            data = self._sealer.open(row[0], f"{self.client_id}|blobs|{digest}".encode())
        except CryptoError as exc:
            raise StoreError(f"blob {digest[:12]}: {exc}") from exc
        if hashlib.sha256(data).hexdigest() != digest:
            raise StoreError(f"blob {digest[:12]} does not match its hash")
        return data

    def has_blob(self, digest: str) -> bool:
        return self._conn.execute("SELECT 1 FROM blobs WHERE sha256=?", (digest,)).fetchone() is not None

    # ---------------------------------------------------------------- drafts
    def autosave(self, kind: str, key: str, payload: Any) -> None:
        _check_kind_key(kind, key)
        plaintext = codec.dumps(payload)
        with _txn(self._conn):
            base = self.latest_version(kind, key)
            blob = self._sealer.seal(plaintext, self._aad("drafts", kind, key, 0))
            self._conn.execute(
                "INSERT INTO drafts(kind,key,base_version,updated_at,payload) VALUES (?,?,?,?,?)"
                " ON CONFLICT(kind,key) DO UPDATE SET base_version=excluded.base_version,"
                " updated_at=excluded.updated_at, payload=excluded.payload",
                (kind, key, base, _now(), blob))

    def drafts(self) -> list[Draft]:
        """Unsaved work, e.g. to offer recovery after a crash."""
        rows = self._conn.execute("SELECT kind,key,base_version,updated_at FROM drafts ORDER BY kind,key").fetchall()
        return [Draft(*r) for r in rows]

    def load_draft(self, kind: str, key: str) -> Any:
        row = self._conn.execute("SELECT payload FROM drafts WHERE kind=? AND key=?", (kind, key)).fetchone()
        if row is None:
            raise KeyError(f"no draft for {kind}/{key}")
        return codec.loads(self._open_blob(row[0], "drafts", kind, key, 0))

    def commit_draft(self, kind: str, key: str, *, author: str, note: str = "recovered draft") -> int:
        d = next((d for d in self.drafts() if d.kind == kind and d.key == key), None)
        if d is None:
            raise KeyError(f"no draft for {kind}/{key}")
        return self.save(kind, key, self.load_draft(kind, key), author=author, note=note, expected_version=d.base_version)

    def discard_draft(self, kind: str, key: str) -> None:
        with _txn(self._conn):
            self._conn.execute("DELETE FROM drafts WHERE kind=? AND key=?", (kind, key))

    # ----------------------------------------------------------- verification
    def verify(self) -> list[str]:
        """Return a list of problems (empty when the file is sound)."""
        problems = []
        ok = self._conn.execute("PRAGMA integrity_check").fetchone()[0]
        if ok != "ok":
            problems.append(f"sqlite integrity_check: {ok}")
        prev = _GENESIS
        for kind, key, version, created, author, note, payload, prev_hash, chain_hash in self._conn.execute(
                "SELECT kind,key,version,created_at,author,note,payload,prev_hash,chain_hash FROM records ORDER BY rowid"):
            if prev_hash != prev:
                problems.append(f"{kind}/{key} v{version}: history chain broken")
            if _chain(prev_hash, kind, key, version, created, author, note, payload) != chain_hash:
                problems.append(f"{kind}/{key} v{version}: record altered")
            try:
                self._sealer.open(payload, self._aad("records", kind, key, version))
            except CryptoError:
                problems.append(f"{kind}/{key} v{version}: failed authentication")
            prev = chain_hash
        return problems

    # ---------------------------------------------------------------- backups
    def backup(self, dest_dir: str | os.PathLike) -> Path:
        dest_dir = Path(dest_dir)
        dest_dir.mkdir(parents=True, exist_ok=True)
        if dest_dir.resolve() == self.path.parent.resolve():
            raise StoreError("backups must go to a different folder from the working file")
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        code = self.meta("client_code") or "client"
        dest = dest_dir / f"{code}-{self.client_id}-{stamp}{self.SUFFIX}"
        partial = dest.with_name(dest.name + ".partial")
        target = sqlite3.connect(str(partial))
        try:
            self._conn.backup(target)
        finally:
            target.close()
        os.replace(partial, dest)
        check = TaxoraFile(dest, _connect(dest), self._sealer, self.client_id)
        try:
            problems = check.verify()
        finally:
            check.close()
        if problems:
            raise StoreError(f"backup failed verification: {problems}")
        return dest

    # --------------------------------------------------------------- password
    def change_password(self, new_password: str | None, *, key_provider: KeyProvider | None = None) -> None:
        """Re-wrap the data key under a new password, or under a key provider
        when ``new_password`` is None. Payloads are not re-encrypted."""
        if not self._sealer.encrypted:
            raise StoreError("file is not encrypted")
        data_key = self._sealer.key
        aad = self._wrap_aad(self.client_id)
        updates: dict[str, bytes] = {}
        if new_password:
            salt = os.urandom(16)
            kek = password_kek(new_password, salt, **SCRYPT_DEFAULTS)
            updates = {"kek_kind": b"password", "kdf_salt": salt,
                       "kdf_params": f"{SCRYPT_DEFAULTS['n']},{SCRYPT_DEFAULTS['r']},{SCRYPT_DEFAULTS['p']}".encode()}
        else:
            if key_provider is None:
                raise StoreError("removing the password needs a key provider")
            kek = key_provider.kek()
            updates = {"kek_kind": b"provider", "kek_id": key_provider.key_id.encode()}
        updates["wrapped_key"] = wrap_key(kek, data_key, aad)
        with _txn(self._conn):
            self._conn.execute("DELETE FROM meta WHERE key IN ('kdf_salt','kdf_params','kek_id')")
            for k, v in updates.items():
                self._conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", (k, v))


@contextmanager
def _txn(conn: sqlite3.Connection) -> Iterator[None]:
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")

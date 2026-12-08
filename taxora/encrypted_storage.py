"""AES-GCM encrypted-at-rest adapter for the transactional Taxora store.

The underlying ClientStore remains unchanged and is used only against a 0600
temporary SQLite file. The temporary plaintext database is removed on close;
the durable .taxora path contains only the authenticated encrypted container.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from . import backup as backup_archive
from .storage import ClientStore

MAGIC = b"TXENC\x00\x01\n"
NONCE_BYTES = 12
KEY_BYTES = 32


class EncryptedStorageError(RuntimeError):
    pass


def _key(key):
    if not isinstance(key, (bytes, bytearray)) or len(key) != KEY_BYTES:
        raise EncryptedStorageError(f"encryption key must be exactly {KEY_BYTES} bytes")
    return bytes(key)


def _decrypt(path, key):
    raw = Path(path).read_bytes()
    if len(raw) <= len(MAGIC) + NONCE_BYTES or not raw.startswith(MAGIC):
        raise EncryptedStorageError("not an encrypted Taxora client file")
    nonce = raw[len(MAGIC):len(MAGIC) + NONCE_BYTES]
    try:
        return AESGCM(key).decrypt(nonce, raw[len(MAGIC) + NONCE_BYTES:], MAGIC)
    except InvalidTag:
        raise EncryptedStorageError("wrong key or encrypted client file was tampered with") from None


def _encrypt(payload, key):
    nonce = os.urandom(NONCE_BYTES)
    return MAGIC + nonce + AESGCM(key).encrypt(nonce, payload, MAGIC)


class EncryptedClientStore:
    """Context-managed encrypted wrapper around :class:`ClientStore`."""

    def __init__(self, path, key):
        self.path = Path(path).expanduser().resolve()
        self.key = _key(key)
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        self._tempdir = tempfile.TemporaryDirectory(prefix="taxora-enc-")
        self._plain = Path(self._tempdir.name) / "client.taxora"
        try:
            self._plain.write_bytes(_decrypt(self.path, self.key))
            os.chmod(self._plain, 0o600)
            self._store = ClientStore(self._plain)
            self._closed = False
        except BaseException:
            self._tempdir.cleanup()
            raise

    @classmethod
    def create(cls, path, key, **identity):
        key = _key(key)
        destination = Path(path).expanduser().resolve()
        if destination.suffix.lower() != ".taxora":
            raise ValueError("Client files must use the .taxora extension.")
        if destination.exists():
            raise FileExistsError(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="taxora-enc-create-") as folder:
            plain = Path(folder) / "client.taxora"
            store = ClientStore.create(plain, **identity)
            store.close()
            payload = plain.read_bytes()
        temporary = destination.with_name(destination.name + ".tmp")
        try:
            fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as handle:
                handle.write(_encrypt(payload, key)); handle.flush(); os.fsync(handle.fileno())
            os.replace(temporary, destination)
        except BaseException:
            temporary.unlink(missing_ok=True)
            destination.unlink(missing_ok=True)
            raise
        return cls(destination, key)

    def __enter__(self):
        return self

    def __getattr__(self, name):
        return getattr(self._store, name)

    def close(self):
        if getattr(self, "_closed", True):
            return
        try:
            self._store.close()
            payload = self._plain.read_bytes()
            temporary = self.path.with_name(self.path.name + ".tmp")
            fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as handle:
                handle.write(_encrypt(payload, self.key)); handle.flush(); os.fsync(handle.fileno())
            os.replace(temporary, self.path)
        finally:
            self._tempdir.cleanup()
            self._closed = True

    def backup_encrypted(self, archive_path):
        """Create an encrypted backup archive from the current transaction state."""
        if getattr(self, "_closed", True):
            raise EncryptedStorageError("encrypted client store is closed")
        self._store._ensure_open()
        self._store._db.execute("PRAGMA wal_checkpoint(FULL)")
        self._store._db.commit()
        return backup_archive.create_backup(self._plain, archive_path, self.key)

    @classmethod
    def restore_encrypted(cls, archive_path, destination, key):
        """Restore an encrypted backup into a new encrypted client container."""
        key = _key(key)
        destination = Path(destination).expanduser().resolve()
        if destination.exists():
            raise FileExistsError(destination)
        with tempfile.TemporaryDirectory(prefix="taxora-enc-restore-") as folder:
            plain = Path(folder) / "client.taxora"
            backup_archive.restore_backup(archive_path, plain, key)
            payload = plain.read_bytes()
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_name(destination.name + ".tmp")
        try:
            fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as handle:
                handle.write(_encrypt(payload, key)); handle.flush(); os.fsync(handle.fileno())
            os.replace(temporary, destination)
        except BaseException:
            temporary.unlink(missing_ok=True)
            destination.unlink(missing_ok=True)
            raise
        return destination

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

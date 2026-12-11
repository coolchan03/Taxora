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
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from . import backup as backup_archive
from .storage import ClientStore

MAGIC = b"TXENC\x00\x01\n"
PASSWORD_MAGIC = b"TXENP\x00\x01\n"
PASSWORD_BACKUP_MAGIC = b"TXBKP\x00\x01\n"
NONCE_BYTES = 12
SALT_BYTES = 16
KEY_BYTES = 32


class EncryptedStorageError(RuntimeError):
    pass


def open_client_store(path, *, key=None, password=None, plaintext=False):
    """Open a store with an explicit storage mode and credential.

    Encrypted access requires exactly one of ``key`` or ``password``. Plaintext
    access is available only when ``plaintext=True`` so callers cannot silently
    downgrade a protected client file.
    """
    if plaintext:
        if key is not None or password is not None:
            raise EncryptedStorageError("plaintext mode cannot include encryption credentials")
        return ClientStore(path)
    if (key is None) == (password is None):
        raise EncryptedStorageError("provide exactly one encryption key or password")
    if password is not None:
        return EncryptedClientStore.open_with_password(path, password)
    return EncryptedClientStore(path, key)


def password_store_provider(password):
    """Return opener/creator callbacks for a password-encrypted app session.

    The password is captured only by the callbacks supplied to a caller-owned
    session; no global credential or implicit plaintext fallback is created.
    """
    if not isinstance(password, str) or not password:
        raise EncryptedStorageError("password must be a non-empty string")

    def opener(path):
        return EncryptedClientStore.open_with_password(path, password)

    def creator(path, **identity):
        return EncryptedClientStore.create_with_password(path, password, **identity)

    return opener, creator


def key_store_provider(key):
    """Return opener/creator callbacks for a raw-key encrypted app session."""
    checked = _key(key)

    def opener(path):
        return EncryptedClientStore(path, checked)

    def creator(path, **identity):
        return EncryptedClientStore.create(path, checked, **identity)

    return opener, creator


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


def _password_key(password, salt):
    if not isinstance(password, str) or not password:
        raise EncryptedStorageError("password must be a non-empty string")
    try:
        return Scrypt(salt=salt, length=KEY_BYTES, n=2**14, r=8, p=1).derive(password.encode("utf-8"))
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise EncryptedStorageError("invalid encryption password") from exc


def _encrypt_password(payload, password, salt=None):
    salt = os.urandom(SALT_BYTES) if salt is None else salt
    if len(salt) != SALT_BYTES:
        raise EncryptedStorageError("invalid password container salt")
    key = _password_key(password, salt)
    nonce = os.urandom(NONCE_BYTES)
    associated_data = PASSWORD_MAGIC + salt
    return associated_data + nonce + AESGCM(key).encrypt(nonce, payload, associated_data)


def _decrypt_password(path, password):
    raw = Path(path).read_bytes()
    minimum = len(PASSWORD_MAGIC) + SALT_BYTES + NONCE_BYTES
    if len(raw) <= minimum or not raw.startswith(PASSWORD_MAGIC):
        raise EncryptedStorageError("not a password-encrypted Taxora client file")
    salt_start = len(PASSWORD_MAGIC)
    salt = raw[salt_start:salt_start + SALT_BYTES]
    nonce_start = salt_start + SALT_BYTES
    nonce = raw[nonce_start:nonce_start + NONCE_BYTES]
    associated_data = PASSWORD_MAGIC + salt
    try:
        key = _password_key(password, salt)
        payload = AESGCM(key).decrypt(nonce, raw[nonce_start + NONCE_BYTES:], associated_data)
    except InvalidTag:
        raise EncryptedStorageError("wrong password or encrypted client file was tampered with") from None
    return key, salt, payload


def _write_atomic(path, payload):
    temporary = path.with_name(path.name + ".tmp")
    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload); handle.flush(); os.fsync(handle.fileno())
        os.replace(temporary, path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


class EncryptedClientStore:
    """Context-managed encrypted wrapper around :class:`ClientStore`."""

    def __init__(self, path, key, *, _payload=None, _password=None, _password_salt=None):
        self.path = Path(path).expanduser().resolve()
        self.key = _key(key)
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        self._tempdir = tempfile.TemporaryDirectory(prefix="taxora-enc-")
        self._plain = Path(self._tempdir.name) / "client.taxora"
        try:
            self._password_salt = _password_salt
            self._password = _password
            self._plain.write_bytes(_decrypt(self.path, self.key) if _payload is None else _payload)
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
        _write_atomic(destination, _encrypt(payload, key))
        return cls(destination, key)

    @classmethod
    def create_with_password(cls, path, password, **identity):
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
        salt = os.urandom(SALT_BYTES)
        key = _password_key(password, salt)
        _write_atomic(destination, _encrypt_password(payload, password, salt))
        return cls(destination, key, _payload=payload, _password=password, _password_salt=salt)

    @classmethod
    def open_with_password(cls, path, password):
        key, salt, payload = _decrypt_password(path, password)
        return cls(path, key, _payload=payload, _password=password, _password_salt=salt)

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
            if self._password_salt is None:
                encoded = _encrypt(payload, self.key)
            else:
                encoded = _encrypt_password(payload, self._password, self._password_salt)
            _write_atomic(self.path, encoded)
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

    def change_password(self, new_password):
        """Rotate a password-backed container to a fresh salt and key."""
        if self._password is None:
            raise EncryptedStorageError("password rotation requires a password-backed store")
        self._store._ensure_open()
        self._store._db.execute("PRAGMA wal_checkpoint(FULL)")
        self._store._db.commit()
        payload = self._plain.read_bytes()
        salt = os.urandom(SALT_BYTES)
        key = _password_key(new_password, salt)
        encoded = _encrypt_password(payload, new_password, salt)
        _write_atomic(self.path, encoded)
        self.key = key
        self._password = new_password
        self._password_salt = salt

    def backup_encrypted_with_password(self, archive_path):
        """Create an encrypted backup using this password-backed container's key."""
        if self._password is None:
            raise EncryptedStorageError("store was not opened with a password")
        with tempfile.TemporaryDirectory(prefix="taxora-enc-backup-") as folder:
            raw_archive = Path(folder) / "backup.bin"
            manifest = self.backup_encrypted(raw_archive)
            _write_atomic(Path(archive_path),
                          PASSWORD_BACKUP_MAGIC + self._password_salt + raw_archive.read_bytes())
        return manifest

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

    @classmethod
    def restore_encrypted_with_password(cls, archive_path, destination, password):
        """Restore an encrypted backup into a password-backed client container."""
        destination = Path(destination).expanduser().resolve()
        if destination.exists():
            raise FileExistsError(destination)
        raw_archive = Path(archive_path).read_bytes()
        header_len = len(PASSWORD_BACKUP_MAGIC) + SALT_BYTES
        if len(raw_archive) <= header_len or not raw_archive.startswith(PASSWORD_BACKUP_MAGIC):
            raise EncryptedStorageError("not a password-encrypted Taxora backup archive")
        salt = raw_archive[len(PASSWORD_BACKUP_MAGIC):header_len]
        key = _password_key(password, salt)
        with tempfile.TemporaryDirectory(prefix="taxora-enc-restore-") as folder:
            plain = Path(folder) / "client.taxora"
            raw_backup = Path(folder) / "backup.bin"
            raw_backup.write_bytes(raw_archive[header_len:])
            try:
                backup_archive.restore_backup(raw_backup, plain, key)
            except backup_archive.BackupError as exc:
                raise EncryptedStorageError("wrong password or encrypted backup was tampered with") from exc
            payload = plain.read_bytes()
        destination.parent.mkdir(parents=True, exist_ok=True)
        _write_atomic(destination, _encrypt_password(payload, password, salt))
        return destination

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

"""AES-GCM encrypted-at-rest adapter for the transactional Taxora store.

The underlying ClientStore remains unchanged and is used only against a 0600
temporary SQLite file. The temporary plaintext database is removed on close
(a crash or power loss can leave it behind); the durable .taxora path contains
only the authenticated encrypted container.

Password container, version 2 (written; version 1 is still read):
    MAGIC (8) | KDF id (1, 1=scrypt) | log2 n (1) | r (1) | p (1)
    | salt (16) | nonce (12) | AES-256-GCM ciphertext+tag
Everything before the ciphertext is bound as associated data. Salt and nonce are
new on every write. Password backups use the same layout with their own magic.

There is no password recovery: a lost password means the data is lost.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
import unicodedata
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from . import backup as backup_archive
from .storage import ClientStore, StorageError
from .diagnostics import refuse

MAGIC = b"TXENC\x00\x01\n"
PASSWORD_MAGIC = b"TXENP\x00\x01\n"
PASSWORD_BACKUP_MAGIC = b"TXBKP\x00\x01\n"
PASSWORD_MAGIC_V2 = b"TXENP\x00\x02\n"
PASSWORD_BACKUP_MAGIC_V2 = b"TXBKP\x00\x02\n"
SQLITE_MAGIC = b"SQLite format 3\x00"
KDF_SCRYPT = 1
SCRYPT_LOG2_N, SCRYPT_R, SCRYPT_P = 17, 8, 1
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


def seal_bytes(payload, key):
    """Encrypt arbitrary bytes with a raw 32-byte key, in the client-file container format.

    Used for optional browser recovery copies whose data key is itself wrapped by a password.
    """
    return _encrypt(bytes(payload), _key(key))


def open_bytes(raw, key):
    """Decrypt bytes sealed by seal_bytes. Raises EncryptedStorageError on a wrong key or damage."""
    checked = _key(key)
    if not isinstance(raw, (bytes, bytearray)) or len(raw) <= len(MAGIC) + NONCE_BYTES \
            or bytes(raw[:len(MAGIC)]) != MAGIC:
        raise EncryptedStorageError("not an encrypted Taxora file")
    raw = bytes(raw)
    nonce = raw[len(MAGIC):len(MAGIC) + NONCE_BYTES]
    try:
        return AESGCM(checked).decrypt(nonce, raw[len(MAGIC) + NONCE_BYTES:], MAGIC)
    except InvalidTag:
        raise EncryptedStorageError("wrong key or the encrypted data was tampered with") from None


def _password_key(password, salt, log2_n=14, r=8, p=1):
    if not isinstance(password, str) or not password:
        raise EncryptedStorageError("password must be a non-empty string")
    try:
        return Scrypt(salt=salt, length=KEY_BYTES, n=2**log2_n, r=r, p=p).derive(password.encode("utf-8"))
    except (TypeError, ValueError, UnicodeEncodeError):
        # Not chained: a UnicodeEncodeError carries the password text.
        raise EncryptedStorageError("invalid encryption password") from None


def _encrypt_password(payload, password, magic=PASSWORD_MAGIC_V2):
    """Seal payload in a version 2 password container with a fresh salt and nonce."""
    if not isinstance(password, str) or not password:
        raise EncryptedStorageError("password must be a non-empty string")
    salt = os.urandom(SALT_BYTES)
    key = _password_key(unicodedata.normalize("NFC", password), salt, SCRYPT_LOG2_N, SCRYPT_R, SCRYPT_P)
    nonce = os.urandom(NONCE_BYTES)
    header = magic + bytes((KDF_SCRYPT, SCRYPT_LOG2_N, SCRYPT_R, SCRYPT_P)) + salt + nonce
    return header + AESGCM(key).encrypt(nonce, payload, header)


def _open_v2(raw, password, magic):
    params = len(magic)
    salt_start = params + 4
    nonce_start = salt_start + SALT_BYTES
    body = nonce_start + NONCE_BYTES
    if len(raw) <= body:
        raise EncryptedStorageError("encrypted file is truncated or damaged")
    kdf, log2_n, r, p = raw[params:salt_start]
    # Bounded before deriving, so a damaged header cannot demand unlimited memory or time.
    if kdf != KDF_SCRYPT or not 14 <= log2_n <= 20 or r != 8 or not 1 <= p <= 4:
        raise EncryptedStorageError("encrypted file header is damaged or from a newer Taxora version")
    if not isinstance(password, str) or not password:
        raise EncryptedStorageError("password must be a non-empty string")
    key = _password_key(unicodedata.normalize("NFC", password), raw[salt_start:nonce_start], log2_n, r, p)
    try:
        return AESGCM(key).decrypt(raw[nonce_start:body], raw[body:], raw[:body])
    except InvalidTag:
        raise EncryptedStorageError("wrong password or encrypted client file was tampered with") from None


def _decrypt_password(path, password):
    raw = Path(path).read_bytes()
    if raw.startswith(PASSWORD_MAGIC_V2):
        return _open_v2(raw, password, PASSWORD_MAGIC_V2)
    if raw.startswith(SQLITE_MAGIC):
        raise EncryptedStorageError("this client file is not encrypted; open it without a password")
    salt_start = len(PASSWORD_MAGIC)
    nonce_start = salt_start + SALT_BYTES
    body = nonce_start + NONCE_BYTES
    if len(raw) <= body or not raw.startswith(PASSWORD_MAGIC):
        raise EncryptedStorageError("not a password-encrypted Taxora client file")
    salt = raw[salt_start:nonce_start]
    key = _password_key(password, salt)
    try:
        return AESGCM(key).decrypt(raw[nonce_start:body], raw[body:], PASSWORD_MAGIC + salt)
    except InvalidTag:
        raise EncryptedStorageError("wrong password or encrypted client file was tampered with") from None


def _write_atomic(path, payload):
    backup_archive.write_atomic(path, payload)


def _new_destination(path):
    destination = Path(path).expanduser().resolve()
    if destination.suffix.lower() != ".taxora":
        raise refuse('Encrypted Storage', 'n/a', "Client files must use the .taxora extension.", "Client files must use the .taxora extension.")
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    return destination


def _validated(payload):
    """Return the payload only if it opens as a client store (which may upgrade an old schema)."""
    with tempfile.TemporaryDirectory(prefix="taxora-enc-check-") as folder:
        plain = Path(folder) / "client.taxora"
        plain.write_bytes(payload)
        os.chmod(plain, 0o600)
        try:
            ClientStore(plain).close()
        except (StorageError, ValueError):
            raise EncryptedStorageError("decrypted data is not a valid Taxora client file") from None
        return plain.read_bytes()


def migrate_to_encrypted(source, destination, password, *, remove_original=False):
    """Write a password-encrypted copy of an unencrypted client file.

    The original is kept unless remove_original is true, and is then removed only
    after the copy on disk has been decrypted, compared and opened, and only if the
    original has not changed meanwhile. Removal is an ordinary delete, not a secure wipe.
    """
    source = Path(source).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    with source.open("rb") as handle:
        if handle.read(len(SQLITE_MAGIC)) != SQLITE_MAGIC:
            raise EncryptedStorageError("source is not an unencrypted Taxora client file")
    destination = _new_destination(destination)
    with tempfile.TemporaryDirectory(prefix="taxora-enc-migrate-") as folder:
        snapshot = Path(folder) / "client.taxora"
        with ClientStore(source) as store:
            before = hashlib.sha256(source.read_bytes()).digest()
            store.backup(snapshot)
        payload = snapshot.read_bytes()
    _write_atomic(destination, _encrypt_password(payload, password))
    try:
        if _decrypt_password(destination, password) != payload:
            raise EncryptedStorageError("encrypted copy does not match the original; original kept")
        _validated(payload)
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    if remove_original:
        journals = [source.with_name(source.name + tail) for tail in ("-journal", "-wal")]
        if any(item.exists() for item in journals) or hashlib.sha256(source.read_bytes()).digest() != before:
            raise EncryptedStorageError(
                "the original changed or is in use; it was kept, and the encrypted copy may be out of date")
        source.unlink()
    return destination


def decrypt_to_plaintext(source, destination, password):
    """Write an unencrypted copy of a password-encrypted client file to a new path. The source is kept."""
    payload = _validated(_decrypt_password(Path(source).expanduser(), password))
    destination = _new_destination(destination)
    _write_atomic(destination, payload)
    return destination


def change_password_file(path, current_password, new_password, *, actor):
    """Re-encrypt a client file in place under a new password and record it in the audit log.

    Backups made earlier still open only with the password they were made under.
    """
    if not isinstance(new_password, str) or not new_password:
        raise EncryptedStorageError("the new password must be a non-empty string")
    if unicodedata.normalize("NFC", new_password) == unicodedata.normalize("NFC", current_password or ""):
        raise EncryptedStorageError("the new password is the same as the current one")
    with EncryptedClientStore.open_with_password(path, current_password) as store:
        store.change_password(new_password)
        store.record_audit(actor, "change_password", "client file password changed")
    return Path(path)


def remove_password_file(path, password, *, actor):
    """Replace an encrypted client file with an unencrypted one under the same name.

    The plaintext copy is written beside the file and checked first; the encrypted file is replaced only then.
    """
    path = Path(path).expanduser().resolve()
    staged = path.with_name(path.stem + "-plain.taxora")
    if staged.exists():
        raise EncryptedStorageError(f"{staged.name} already exists; open or remove it first")
    decrypt_to_plaintext(path, staged, password)
    try:
        with ClientStore(staged) as store:
            store.record_audit(actor, "remove_password", "client file is no longer encrypted")
        os.replace(staged, path)
    except BaseException:
        staged.unlink(missing_ok=True)
        raise
    return path


def _starts_with(path, *magics):
    with Path(path).open("rb") as handle:
        return handle.read(8).startswith(magics)


def is_password_encrypted(path):
    """True if the file is a password-encrypted client container (header only; nothing is decrypted)."""
    return _starts_with(path, PASSWORD_MAGIC_V2, PASSWORD_MAGIC)


def is_password_backup(path):
    """True if the file is a password-encrypted backup archive (header only)."""
    return _starts_with(path, PASSWORD_BACKUP_MAGIC_V2, PASSWORD_BACKUP_MAGIC)


def restore_password_backup(archive_path, destination, password, *, actor):
    """Restore a password backup into a new encrypted client file and record who restored it."""
    restored = EncryptedClientStore.restore_encrypted_with_password(archive_path, destination, password)
    try:
        with EncryptedClientStore.open_with_password(restored, password) as store:
            store.record_audit(actor, "restore_backup", f"from {Path(archive_path).name}")
    except BaseException:
        restored.unlink(missing_ok=True)
        raise
    return restored


class EncryptedClientStore:
    """Context-managed encrypted wrapper around :class:`ClientStore`."""

    def __init__(self, path, key, *, _payload=None, _password=None):
        self.path = Path(path).expanduser().resolve()
        self.key = None if _password is not None else _key(key)
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        self._tempdir = tempfile.TemporaryDirectory(prefix="taxora-enc-")
        self._plain = Path(self._tempdir.name) / "client.taxora"
        try:
            self._password = _password
            self._plain.write_bytes(_decrypt(self.path, self.key) if _payload is None else _payload)
            os.chmod(self._plain, 0o600)
            self._store = ClientStore(self._plain)
            self._closed = False
        except BaseException:
            self._tempdir.cleanup()
            raise

    @staticmethod
    def _new_payload(identity):
        with tempfile.TemporaryDirectory(prefix="taxora-enc-create-") as folder:
            plain = Path(folder) / "client.taxora"
            ClientStore.create(plain, **identity).close()
            return plain.read_bytes()

    @classmethod
    def create(cls, path, key, **identity):
        key = _key(key)
        destination = _new_destination(path)
        _write_atomic(destination, _encrypt(cls._new_payload(identity), key))
        return cls(destination, key)

    @classmethod
    def create_with_password(cls, path, password, **identity):
        destination = _new_destination(path)
        payload = cls._new_payload(identity)
        _write_atomic(destination, _encrypt_password(payload, password))
        return cls(destination, None, _payload=payload, _password=password)

    @classmethod
    def open_with_password(cls, path, password):
        return cls(path, None, _payload=_decrypt_password(path, password), _password=password)

    def __enter__(self):
        return self

    def __getattr__(self, name):
        return getattr(self._store, name)

    def close(self):
        """Save and remove the temporary copy. If saving fails the store stays open so close() can be retried."""
        if getattr(self, "_closed", True):
            return
        self._store.close()
        try:
            payload = self._plain.read_bytes()
            if self._password is None:
                encoded = _encrypt(payload, self.key)
            else:
                encoded = _encrypt_password(payload, self._password)
            _write_atomic(self.path, encoded)
        except BaseException:
            self._store = ClientStore(self._plain)
            raise
        self._tempdir.cleanup()
        self._password = None
        self._closed = True

    def _flush(self):
        if getattr(self, "_closed", True):
            raise EncryptedStorageError("encrypted client store is closed")
        self._store._ensure_open().commit()

    def persist(self):
        """Write the committed state to the encrypted file now, without closing."""
        self._flush()
        payload = self._plain.read_bytes()
        if self._password is None:
            encoded = _encrypt(payload, self.key)
        else:
            encoded = _encrypt_password(payload, self._password)
        _write_atomic(self.path, encoded)

    def backup_encrypted(self, archive_path):
        """Create an encrypted backup archive from the current transaction state."""
        self._flush()
        if self._password is not None:
            return self.backup_encrypted_with_password(archive_path)
        backup_archive._refuse_same_file(self.path, archive_path)
        return backup_archive.create_backup(self._plain, archive_path, self.key)

    def change_password(self, new_password):
        """Re-encrypt a password-backed container under a new password."""
        if self._password is None:
            raise EncryptedStorageError("password rotation requires a password-backed store")
        self._flush()
        _write_atomic(self.path, _encrypt_password(self._plain.read_bytes(), new_password))
        self._password = new_password

    def backup_encrypted_with_password(self, archive_path):
        """Create a password-encrypted backup archive of this store."""
        if getattr(self, "_password", None) is None:
            raise EncryptedStorageError("store was not opened with a password")
        self._flush()
        backup_archive._refuse_same_file(self.path, archive_path)
        manifest, plaintext = backup_archive.pack(self._plain.read_bytes(), self.path.name)
        _write_atomic(Path(archive_path),
                      _encrypt_password(plaintext, self._password, PASSWORD_BACKUP_MAGIC_V2))
        return manifest

    @classmethod
    def restore_encrypted(cls, archive_path, destination, key):
        """Restore an encrypted backup into a new encrypted client container."""
        key = _key(key)
        destination = _new_destination(destination)
        with tempfile.TemporaryDirectory(prefix="taxora-enc-restore-") as folder:
            plain = Path(folder) / "client.taxora"
            backup_archive.restore_backup(archive_path, plain, key)
            payload = _validated(plain.read_bytes())
        _write_atomic(destination, _encrypt(payload, key))
        return destination

    @classmethod
    def restore_encrypted_with_password(cls, archive_path, destination, password):
        """Restore an encrypted backup into a new password-backed client container."""
        destination = Path(destination).expanduser().resolve()
        if destination.exists():
            raise FileExistsError(destination)
        raw = Path(archive_path).read_bytes()
        try:
            if raw.startswith(PASSWORD_BACKUP_MAGIC_V2):
                _, payload = backup_archive.unpack(_open_v2(raw, password, PASSWORD_BACKUP_MAGIC_V2))
            else:
                header = len(PASSWORD_BACKUP_MAGIC) + SALT_BYTES
                if len(raw) <= header or not raw.startswith(PASSWORD_BACKUP_MAGIC):
                    raise EncryptedStorageError("not a password-encrypted Taxora backup archive")
                key = _password_key(password, raw[len(PASSWORD_BACKUP_MAGIC):header])
                with tempfile.TemporaryDirectory(prefix="taxora-enc-restore-") as folder:
                    plain = Path(folder) / "client.taxora"
                    inner = Path(folder) / "backup.bin"
                    inner.write_bytes(raw[header:])
                    backup_archive.restore_backup(inner, plain, key)
                    payload = plain.read_bytes()
        except backup_archive.BackupError as exc:
            raise EncryptedStorageError("wrong password or encrypted backup was tampered with") from exc
        payload = _validated(payload)
        destination = _new_destination(destination)
        _write_atomic(destination, _encrypt_password(payload, password))
        return destination

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

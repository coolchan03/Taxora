"""Encrypted backup archives for .taxora files.

Archive layout (all binary):
    MAGIC (8 bytes)  | NONCE (12 bytes) | AES-256-GCM ciphertext+tag

The plaintext is: 4-byte big-endian manifest length | JSON manifest | payload.
The manifest records the SHA-256 and size of the payload. MAGIC is bound as
associated data, so header tampering is also rejected.

The caller supplies the key. No default key is generated or stored here;
encryption-at-rest defaults belong to a separate decision (item 13.2).
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC = b"TXBAK\x00\x01\n"
FORMAT = "taxora-backup"
FORMAT_VERSION = 1
NONCE_BYTES = 12
KEY_BYTES = 32


class BackupError(Exception):
    """Raised when a backup cannot be created, or an archive cannot be trusted."""


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _check_key(key: bytes) -> bytes:
    if not isinstance(key, (bytes, bytearray)) or len(key) != KEY_BYTES:
        raise BackupError(
            f"backup key must be exactly {KEY_BYTES} bytes; refusing to run without one"
        )
    return bytes(key)


def write_atomic(path, payload: bytes) -> None:
    """Write via a uniquely named 0600 temp file, fsync, then atomic replace. The target is whole old or whole new."""
    path = Path(path)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    if os.name == "posix":
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)


def _refuse_same_file(source, archive) -> None:
    source, archive = Path(source), Path(archive)
    if archive.resolve() == source.resolve() or (archive.exists() and source.exists() and archive.samefile(source)):
        raise BackupError("the backup archive must not be the client file itself")


def create_backup(source_path, archive_path, key: bytes) -> dict:
    """Encrypt the .taxora file at source_path into archive_path. Returns the manifest."""
    key = _check_key(key)
    _refuse_same_file(source_path, archive_path)
    manifest, plaintext = pack(Path(source_path).read_bytes(), Path(source_path).name)
    nonce = os.urandom(NONCE_BYTES)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, MAGIC)
    write_atomic(archive_path, MAGIC + nonce + ciphertext)
    return manifest


def pack(payload: bytes, source_name: str) -> tuple[dict, bytes]:
    """Return the manifest and the backup plaintext (manifest length, manifest, payload)."""
    manifest = {
        "format": FORMAT,
        "version": FORMAT_VERSION,
        "source_name": source_name,
        "sha256": sha256_hex(payload),
        "size": len(payload),
    }
    manifest_bytes = json.dumps(manifest, sort_keys=True).encode("utf-8")
    return manifest, len(manifest_bytes).to_bytes(4, "big") + manifest_bytes + payload


def unpack(plaintext: bytes) -> tuple[dict, bytes]:
    """Check a decrypted backup plaintext against its manifest; return (manifest, payload)."""
    if len(plaintext) < 4:
        raise BackupError("corrupt backup payload")
    manifest_len = int.from_bytes(plaintext[:4], "big")
    manifest_end = 4 + manifest_len
    if manifest_end > len(plaintext):
        raise BackupError("corrupt backup manifest")
    try:
        manifest = json.loads(plaintext[4:manifest_end].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise BackupError("corrupt backup manifest") from None
    payload = plaintext[manifest_end:]

    if (
        manifest.get("format") != FORMAT
        or manifest.get("version") != FORMAT_VERSION
        or manifest.get("size") != len(payload)
        or manifest.get("sha256") != sha256_hex(payload)
    ):
        raise BackupError("manifest hash does not match restored data; nothing replaced")
    return manifest, payload


def restore_backup(archive_path, dest_path, key: bytes, overwrite: bool = False) -> dict:
    """Decrypt, verify the manifest hash, then write dest_path. Returns the manifest.

    Nothing is written if the key is wrong, the archive was tampered with, or the
    manifest hash does not match. Existing files are only replaced when overwrite=True.
    """
    key = _check_key(key)
    dest = Path(dest_path)
    if dest.exists() and not overwrite:
        raise FileExistsError(f"{dest} exists; pass overwrite=True to replace it")

    raw = Path(archive_path).read_bytes()
    if len(raw) < len(MAGIC) + NONCE_BYTES or not raw.startswith(MAGIC):
        raise BackupError("not a Taxora backup archive")
    nonce = raw[len(MAGIC):len(MAGIC) + NONCE_BYTES]
    ciphertext = raw[len(MAGIC) + NONCE_BYTES:]
    try:
        plaintext = AESGCM(key).decrypt(nonce, ciphertext, MAGIC)
    except InvalidTag:
        raise BackupError("wrong key or archive has been tampered with") from None

    manifest, payload = unpack(plaintext)

    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=dest.parent, prefix=dest.name + ".", suffix=".restore")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, dest)
    except BaseException:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return manifest


def backup_store(store, archive_path, key: bytes) -> dict:
    """Encrypted backup of an open ClientStore using SQLite's online copy (safe while the store is open)."""
    _check_key(key)
    archive = Path(archive_path)
    _refuse_same_file(store.path, archive)
    with tempfile.TemporaryDirectory(prefix="taxora-backup-") as tmp:
        snapshot = Path(tmp) / (Path(store.path).name)
        store.backup(snapshot)
        manifest = create_backup(snapshot, archive, key)
    return manifest


def restore_store(archive_path, dest_path, key: bytes, *, actor: str, overwrite: bool = False) -> dict:
    """Restore into dest_path only if the decrypted file opens as a valid .taxora store.

    The restored file gets an audit entry naming who restored it. Nothing is left at dest_path on failure.
    """
    from taxora.storage import ClientStore, StorageError  # local import: backup stays usable without storage

    dest = Path(dest_path)
    if dest.exists() and not overwrite:
        raise FileExistsError(f"{dest} exists; pass overwrite=True to replace it")
    if not actor or not str(actor).strip():
        raise BackupError("a restore needs the name of the person restoring")
    with tempfile.TemporaryDirectory(prefix="taxora-restore-") as tmp:
        staged = Path(tmp) / dest.name
        manifest = restore_backup(archive_path, staged, key)
        try:
            with ClientStore(staged) as store:
                store.record_audit(str(actor).strip(), "restore_backup", f"from {Path(archive_path).name}")
        except (StorageError, ValueError, OSError) as exc:
            raise BackupError(f"restored file is not a valid client store: {exc}") from None
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.replace(staged, dest) if staged.stat().st_dev == dest.parent.stat().st_dev else _copy_over(staged, dest)
    return manifest


def _copy_over(source: Path, dest: Path) -> None:
    fd, tmp_name = tempfile.mkstemp(dir=dest.parent, prefix=dest.name + ".", suffix=".restore")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(source.read_bytes())
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, dest)
    except BaseException:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise

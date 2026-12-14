"""Encryption for .taxora files.

Each file has a random 256-bit data key. Payloads are sealed with
AES-256-GCM using the data key; the associated data binds each ciphertext to
its client, record and version so rows cannot be swapped. The data key is
itself wrapped (AES-256-GCM) by a key-encryption key that comes either from
an optional client password (scrypt) or, by default, from a
:class:`KeyProvider` such as the OS keystore (Windows DPAPI in the desktop
app). Encryption is on by default; plaintext files must be asked for.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from typing import Protocol

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

__all__ = ["KeyProvider", "StaticKeyProvider", "CryptoError", "Sealer", "wrap_key", "unwrap_key",
           "password_kek", "SCRYPT_DEFAULTS"]

SCRYPT_DEFAULTS = {"n": 2**15, "r": 8, "p": 1}


class CryptoError(ValueError):
    pass


class KeyProvider(Protocol):
    """Supplies a 32-byte key-encryption key for files without a password."""

    key_id: str

    def kek(self) -> bytes: ...


@dataclass
class StaticKeyProvider:
    """A provider holding a key in memory (tests, or keys fetched elsewhere)."""

    key: bytes
    key_id: str = "static"

    def __post_init__(self) -> None:
        if len(self.key) != 32:
            raise CryptoError("key must be 32 bytes")

    def kek(self) -> bytes:
        return self.key


def password_kek(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    if not password:
        raise CryptoError("empty password")
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=32, maxmem=2**26)


def wrap_key(kek: bytes, data_key: bytes, aad: bytes) -> bytes:
    nonce = os.urandom(12)
    return nonce + AESGCM(kek).encrypt(nonce, data_key, aad)


def unwrap_key(kek: bytes, blob: bytes, aad: bytes) -> bytes:
    try:
        return AESGCM(kek).decrypt(blob[:12], blob[12:], aad)
    except InvalidTag as exc:
        raise CryptoError("wrong password or key, or the file header was altered") from exc


class Sealer:
    def __init__(self, data_key: bytes | None) -> None:
        self.key = data_key
        self._aes = AESGCM(data_key) if data_key else None

    @property
    def encrypted(self) -> bool:
        return self._aes is not None

    def seal(self, plaintext: bytes, aad: bytes) -> bytes:
        if self._aes is None:
            return plaintext
        nonce = os.urandom(12)
        return nonce + self._aes.encrypt(nonce, plaintext, aad)

    def open(self, blob: bytes, aad: bytes) -> bytes:
        if self._aes is None:
            return blob
        try:
            return self._aes.decrypt(blob[:12], blob[12:], aad)
        except InvalidTag as exc:
            raise CryptoError("record failed authentication; it was altered or moved") from exc

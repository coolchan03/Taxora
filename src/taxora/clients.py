"""Clients, permanent IDs and taxpayer identification numbers.

Every client has two identifiers:

* ``client_id`` — permanent, generated once, never reused or edited. It is a
  ULID (26 Crockford base32 characters) so that it sorts by creation time.
* ``client_code`` — the short code a preparer types and sorts by
  (e.g. ``SMITH001``). It can be renamed; history keeps the old code.

TINs (SSN, ITIN, EIN) are validated for structure only and are masked for
display. Validation never "fixes" a number.
"""

from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass, field
from enum import Enum

__all__ = [
    "ClientError",
    "EntityType",
    "RETURN_TYPES",
    "new_client_id",
    "is_client_id",
    "normalize_client_code",
    "TinKind",
    "Tin",
    "Client",
    "ClientDirectory",
]

_CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
_ULID_RE = re.compile(r"^[0-7][0-9A-HJKMNP-TV-Z]{25}$")
_CODE_RE = re.compile(r"^[A-Z0-9][A-Z0-9_.-]{0,19}$")


class ClientError(ValueError):
    pass


class EntityType(str, Enum):
    INDIVIDUAL = "individual"
    NONRESIDENT_INDIVIDUAL = "nonresident_individual"
    PARTNERSHIP = "partnership"
    S_CORPORATION = "s_corporation"
    C_CORPORATION = "c_corporation"
    HOMEOWNERS_ASSOCIATION = "homeowners_association"
    EXEMPT_ORGANIZATION = "exempt_organization"
    ESTATE_OR_TRUST = "estate_or_trust"
    ESTATE = "estate"  # estate tax (706)
    GIFT = "gift"  # gift tax (709), filed by an individual donor


# Primary federal return for each entity type (MASTER_PLAN.md scope).
RETURN_TYPES: dict[EntityType, tuple[str, ...]] = {
    EntityType.INDIVIDUAL: ("1040",),
    EntityType.NONRESIDENT_INDIVIDUAL: ("1040-NR",),
    EntityType.PARTNERSHIP: ("1065",),
    EntityType.S_CORPORATION: ("1120-S",),
    EntityType.C_CORPORATION: ("1120",),
    EntityType.HOMEOWNERS_ASSOCIATION: ("1120-H",),
    EntityType.EXEMPT_ORGANIZATION: ("990",),
    EntityType.ESTATE_OR_TRUST: ("1041",),
    EntityType.ESTATE: ("706",),
    EntityType.GIFT: ("709",),
}


def new_client_id(*, now_ms: int | None = None, randomness: bytes | None = None) -> str:
    """Generate a ULID: 48-bit millisecond timestamp + 80 random bits."""
    ts = int(time.time() * 1000) if now_ms is None else now_ms
    if not 0 <= ts < 2**48:
        raise ClientError("timestamp out of range")
    rnd = os.urandom(10) if randomness is None else randomness
    if len(rnd) != 10:
        raise ClientError("randomness must be 10 bytes")
    value = (ts << 80) | int.from_bytes(rnd, "big")
    chars = []
    for _ in range(26):
        chars.append(_CROCKFORD[value & 31])
        value >>= 5
    return "".join(reversed(chars))


def is_client_id(value: str) -> bool:
    return isinstance(value, str) and bool(_ULID_RE.match(value))


def normalize_client_code(code: str) -> str:
    if not isinstance(code, str):
        raise ClientError("client code must be text")
    norm = code.strip().upper()
    if not _CODE_RE.match(norm):
        raise ClientError("client code must be 1-20 characters: letters, digits, '_', '.', '-', starting with a letter or digit")
    return norm


class TinKind(str, Enum):
    SSN = "ssn"
    ITIN = "itin"
    EIN = "ein"


def _itin_group_ok(group: int) -> bool:
    return 50 <= group <= 65 or 70 <= group <= 88 or 90 <= group <= 92 or 94 <= group <= 99


@dataclass(frozen=True)
class Tin:
    kind: TinKind
    digits: str = field(repr=False)

    def __init__(self, kind: TinKind | str, value: str) -> None:
        kind = TinKind(kind)
        digits = re.sub(r"[\s-]", "", value or "")
        if not re.fullmatch(r"\d{9}", digits):
            raise ClientError(f"{kind.value.upper()} must be 9 digits")
        area, group, serial = int(digits[:3]), int(digits[3:5]), int(digits[5:])
        if kind is TinKind.SSN:
            if area == 0 or area == 666 or area >= 900 or group == 0 or serial == 0:
                raise ClientError("not a structurally valid SSN")
        elif kind is TinKind.ITIN:
            if digits[0] != "9" or not _itin_group_ok(group):
                raise ClientError("not a structurally valid ITIN")
        elif kind is TinKind.EIN:
            if digits[:2] in {"00", "07", "08", "09", "17", "18", "19", "28", "29", "49", "69", "70", "78", "79", "89", "96", "97"}:
                raise ClientError("EIN prefix is not assigned by the IRS")
        object.__setattr__(self, "kind", kind)
        object.__setattr__(self, "digits", digits)

    def formatted(self) -> str:
        d = self.digits
        return f"{d[:2]}-{d[2:]}" if self.kind is TinKind.EIN else f"{d[:3]}-{d[3:5]}-{d[5:]}"

    def masked(self) -> str:
        return ("XX-XXX" + self.digits[5:]) if self.kind is TinKind.EIN else ("XXX-XX-" + self.digits[5:])

    def __str__(self) -> str:  # never print the full number by accident
        return self.masked()


@dataclass
class Client:
    client_id: str
    client_code: str
    name: str
    entity_type: EntityType
    tin: Tin | None = None
    code_history: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not is_client_id(self.client_id):
            raise ClientError("client_id must be a ULID")
        self.client_code = normalize_client_code(self.client_code)
        self.entity_type = EntityType(self.entity_type)
        if not self.name or not self.name.strip():
            raise ClientError("client name is required")
        if self.tin is not None:
            expected = {TinKind.EIN} if self.entity_type not in (EntityType.INDIVIDUAL, EntityType.NONRESIDENT_INDIVIDUAL, EntityType.GIFT) else {TinKind.SSN, TinKind.ITIN}
            if self.entity_type is EntityType.ESTATE:
                expected = {TinKind.SSN, TinKind.EIN}
            if self.tin.kind not in expected:
                raise ClientError(f"{self.entity_type.value} client cannot use a {self.tin.kind.value.upper()}")

    @property
    def return_types(self) -> tuple[str, ...]:
        return RETURN_TYPES[self.entity_type]

    def sort_key(self) -> tuple[str, str]:
        return (self.client_code, self.client_id)


class ClientDirectory:
    """In-memory index enforcing unique client codes and permanent IDs."""

    def __init__(self) -> None:
        self._by_id: dict[str, Client] = {}
        self._by_code: dict[str, str] = {}

    def add(self, client: Client) -> Client:
        if client.client_id in self._by_id:
            raise ClientError("client_id already exists")
        if client.client_code in self._by_code:
            raise ClientError(f"client code {client.client_code} is already used")
        self._by_id[client.client_id] = client
        self._by_code[client.client_code] = client.client_id
        return client

    def create(self, code: str, name: str, entity_type: EntityType | str, tin: Tin | None = None) -> Client:
        return self.add(Client(new_client_id(), code, name, EntityType(entity_type), tin))

    def rename_code(self, client_id: str, new_code: str) -> Client:
        client = self._by_id[client_id]
        new_code = normalize_client_code(new_code)
        if new_code == client.client_code:
            return client
        if new_code in self._by_code:
            raise ClientError(f"client code {new_code} is already used")
        del self._by_code[client.client_code]
        client.code_history.append(client.client_code)
        client.client_code = new_code
        self._by_code[new_code] = client_id
        return client

    def by_code(self, code: str) -> Client:
        return self._by_id[self._by_code[normalize_client_code(code)]]

    def by_id(self, client_id: str) -> Client:
        return self._by_id[client_id]

    def sorted(self, key: str = "code") -> list[Client]:
        if key == "code":
            return sorted(self._by_id.values(), key=Client.sort_key)
        if key == "id":
            return sorted(self._by_id.values(), key=lambda c: c.client_id)
        if key == "name":
            return sorted(self._by_id.values(), key=lambda c: (c.name.casefold(), c.client_id))
        raise ClientError(f"unknown sort key {key!r}")

    def __len__(self) -> int:
        return len(self._by_id)

"""Client identity and safe tax-year transfer candidate (Python 3.10+)."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date
import json
import re
import sqlite3
from typing import Any, Iterable, Mapping
from uuid import UUID, uuid4


class ClientYearError(ValueError):
    """Invalid request; messages deliberately omit identity values."""


class Conflict(ClientYearError):
    """Stale revision, duplicate client code, or existing destination value."""


class Locked(ClientYearError):
    """A locked snapshot cannot be modified by this workflow."""


KINDS = frozenset({'individual', 'corporation', 'partnership', 'trust', 'estate', 'nonprofit', 'other'})
IDENTITY_FIELDS = frozenset({'legal_name', 'taxpayer_id_ref', 'date_of_birth', 'formation_date'})
CODE = re.compile(r'[A-Z0-9][A-Z0-9_-]{0,39}', re.ASCII)


@dataclass(frozen=True)
class Client:
    client_id: str
    code: str
    kind: str


@dataclass(frozen=True)
class YearSnapshot:
    client_id: str
    year: int
    revision: int
    locked: bool
    identity: dict[str, str] = field(repr=False)
    annual: dict[str, Any] = field(repr=False)


@dataclass(frozen=True)
class TransferPlan:
    client_id: str
    source_year: int
    target_year: int
    source_revision: int
    target_revision: int | None
    candidates: dict[str, str] = field(repr=False)
    excluded: dict[str, str]


@dataclass(frozen=True)
class TransferReceipt:
    event_id: str
    client_id: str
    source_year: int
    source_revision: int
    target_year: int
    target_revision: int
    copied_fields: tuple[str, ...]


def _uuid(value: str) -> str:
    try:
        if not isinstance(value, str) or str(UUID(value)) != value:
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        raise ClientYearError('Expected canonical opaque UUID') from None
    return value


def _year(year: int) -> int:
    if type(year) is not int or not 2010 <= year <= 9999:
        raise ClientYearError('Invalid calendar tax year (2010 onward only)')
    return year


def _revision(value: int | None) -> int | None:
    if value is not None and (type(value) is not int or value < 1):
        raise ClientYearError('Invalid expected revision')
    return value


def _identity_value(key: str, value: str, kind: str, year: int) -> str:
    if key not in IDENTITY_FIELDS or not isinstance(value, str):
        raise ClientYearError('Unsupported identity field or value type')
    if key == 'legal_name':
        if not value.strip() or len(value) > 512 or any(ord(c) < 32 for c in value):
            raise ClientYearError('Invalid legal name')
    elif key == 'taxpayer_id_ref':
        _uuid(value)  # An opaque reference to a separately protected identity vault.
    else:
        if (key == 'date_of_birth') != (kind == 'individual'):
            raise ClientYearError('Identity date does not match client kind')
        try:
            parsed = date.fromisoformat(value)
            if parsed.isoformat() != value or parsed.year > year:
                raise ValueError
        except ValueError:
            raise ClientYearError('Identity date is invalid for target year') from None
    return value


def _identity(values: Mapping[str, str], kind: str, year: int) -> dict[str, str]:
    if not isinstance(values, Mapping):
        raise ClientYearError('Identity must be a mapping')
    return {k: _identity_value(k, v, kind, year) for k, v in values.items()}


def _exact_json(value: Any, depth: int = 0) -> Any:
    # Monetary inputs belong to the engine's typed schema. This generic snapshot
    # accepts integer cents or decimal strings, never binary floats or NaN.
    if depth > 64:
        raise ClientYearError('Snapshot nesting limit exceeded')
    if value is None or type(value) in (str, int, bool):
        return value
    if type(value) is list:
        return [_exact_json(v, depth + 1) for v in value]
    if isinstance(value, Mapping) and all(type(k) is str for k in value):
        return {k: _exact_json(v, depth + 1) for k, v in value.items()}
    raise ClientYearError('Annual input must be exact JSON without floats')


def _annual(values: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(values, Mapping):
        raise ClientYearError('Annual inputs must be a mapping')
    return _exact_json(values)


def _dump(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(',', ':'))


_SCHEMA = (
    '''CREATE TABLE IF NOT EXISTS txcy_client (
        client_id TEXT PRIMARY KEY NOT NULL,
        code TEXT NOT NULL UNIQUE,
        kind TEXT NOT NULL
    )''',
    '''CREATE TABLE IF NOT EXISTS txcy_year_revision (
        client_id TEXT NOT NULL REFERENCES txcy_client(client_id),
        year INTEGER NOT NULL CHECK(year BETWEEN 2010 AND 9999),
        revision INTEGER NOT NULL CHECK(revision >= 1),
        locked INTEGER NOT NULL CHECK(locked IN (0, 1)),
        identity_json TEXT NOT NULL,
        annual_json TEXT NOT NULL,
        PRIMARY KEY(client_id, year, revision)
    )''',
    '''CREATE TABLE IF NOT EXISTS txcy_transfer (
        event_id TEXT PRIMARY KEY NOT NULL,
        client_id TEXT NOT NULL,
        source_year INTEGER NOT NULL,
        source_revision INTEGER NOT NULL,
        target_year INTEGER NOT NULL,
        target_revision INTEGER NOT NULL,
        copied_fields_json TEXT NOT NULL,
        reviewer_ref TEXT NOT NULL,
        CHECK(source_year <> target_year),
        UNIQUE(client_id, target_year, target_revision),
        FOREIGN KEY(client_id, source_year, source_revision)
            REFERENCES txcy_year_revision(client_id, year, revision),
        FOREIGN KEY(client_id, target_year, target_revision)
            REFERENCES txcy_year_revision(client_id, year, revision)
    )''',
)


class ClientYearStore:
    """Candidate data adapter; host owns connection, encryption, auth and migration.

    Every write is its own transaction. Use a connection with no ambient
    transaction; don't share one connection concurrently between threads.
    No filesystem paths, vault access, filing or network operations here.
    """

    def __init__(self, connection: sqlite3.Connection):
        self.db = connection
        if self.db.in_transaction:
            raise ClientYearError('Ambient transaction is not supported')
        self.db.execute('PRAGMA foreign_keys = ON')
        if self.db.execute('PRAGMA foreign_keys').fetchone()[0] != 1:
            raise ClientYearError('Foreign keys must be enabled')
        with self._transaction():
            for statement in _SCHEMA:
                self.db.execute(statement)

    @contextmanager
    def _transaction(self, *, write: bool = True):
        if self.db.in_transaction:
            raise ClientYearError('Ambient transaction is not supported')
        self.db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise

    def create_client(self, code: str, kind: str) -> Client:
        if not isinstance(code, str) or not CODE.fullmatch(code):
            raise ClientYearError('Client code must be 1-40 uppercase ASCII letters, digits, hyphens or underscores')
        if not isinstance(kind, str) or kind not in KINDS:
            raise ClientYearError('Unknown client kind')
        result = Client(str(uuid4()), code, kind)
        with self._transaction():
            try:
                self.db.execute('INSERT INTO txcy_client VALUES (?, ?, ?)',
                                (result.client_id, result.code, result.kind))
            except sqlite3.IntegrityError:
                raise Conflict('Client code or ID already exists') from None
        return result

    def client(self, client_id: str) -> Client:
        row = self.db.execute('SELECT client_id, code, kind FROM txcy_client WHERE client_id=?',
                              (_uuid(client_id),)).fetchone()
        if row is None:
            raise ClientYearError('Client not found')
        return Client(*row)

    def list_clients(self) -> tuple[Client, ...]:
        return tuple(Client(*r) for r in self.db.execute(
            'SELECT client_id, code, kind FROM txcy_client ORDER BY code'))

    def _find(self, client_id: str, year: int, revision: int | None = None) -> YearSnapshot | None:
        self.client(client_id)
        _year(year)
        _revision(revision)
        query = ('SELECT client_id, year, revision, locked, identity_json, annual_json '
                 'FROM txcy_year_revision WHERE client_id=? AND year=?')
        args = (client_id, year)
        if revision is not None:
            query += ' AND revision=?'
            args += (revision,)
        row = self.db.execute(query + ' ORDER BY revision DESC LIMIT 1', args).fetchone()
        if row is None:
            return None
        return YearSnapshot(row[0], row[1], row[2], bool(row[3]), json.loads(row[4]), json.loads(row[5]))

    def get_year(self, client_id: str, year: int, revision: int | None = None) -> YearSnapshot:
        found = self._find(client_id, year, revision)
        if found is None:
            raise ClientYearError('Tax-year snapshot not found')
        return found

    def list_years(self, client_id: str) -> tuple[int, ...]:
        self.client(client_id)
        return tuple(r[0] for r in self.db.execute(
            'SELECT DISTINCT year FROM txcy_year_revision WHERE client_id=? ORDER BY year', (client_id,)))

    def _append(self, client_id: str, year: int, previous: YearSnapshot | None,
                identity: dict[str, str], annual: dict[str, Any], locked: bool = False) -> YearSnapshot:
        revision = 1 if previous is None else previous.revision + 1
        self.db.execute('INSERT INTO txcy_year_revision VALUES (?, ?, ?, ?, ?, ?)',
                        (client_id, year, revision, int(locked), _dump(identity), _dump(annual)))
        return self.get_year(client_id, year, revision)

    @staticmethod
    def _check(current: YearSnapshot | None, expected: int | None) -> None:
        _revision(expected)
        if (current.revision if current else None) != expected:
            raise Conflict('Tax-year revision changed; reload before saving')
        if current and current.locked:
            raise Locked('Tax-year snapshot is locked')

    def save_year(self, client_id: str, year: int, *, expected_revision: int | None,
                  identity: Mapping[str, str], annual: Mapping[str, Any]) -> YearSnapshot:
        """Save a full draft snapshot; None revision explicitly means create only."""
        _year(year)
        with self._transaction():
            client = self.client(client_id)
            current = self._find(client_id, year)
            self._check(current, expected_revision)
            return self._append(client_id, year, current,
                                _identity(identity, client.kind, year), _annual(annual))

    def lock_year(self, client_id: str, year: int, *, expected_revision: int) -> YearSnapshot:
        """Local data lock only; not a filing status or IRS acceptance."""
        with self._transaction():
            current = self.get_year(client_id, year)
            self._check(current, expected_revision)
            return self._append(client_id, year, current, current.identity, current.annual, locked=True)

    def _plan(self, client_id: str, source_year: int, target_year: int) -> TransferPlan:
        _year(source_year)
        _year(target_year)
        if source_year == target_year:
            raise ClientYearError('Transfer requires different tax years')
        client = self.client(client_id)
        source = self.get_year(client_id, source_year)
        target = self._find(client_id, target_year)
        if target and target.locked:
            raise Locked('Destination tax year is locked')
        candidates: dict[str, str] = {}
        excluded: dict[str, str] = {}
        # A known birth/formation date after the target year means the
        # taxpayer did not yet exist under this identity. Do not propose
        # even names or identifiers for that earlier return.
        start = source.identity.get("date_of_birth") or source.identity.get("formation_date")
        if start and date.fromisoformat(start).year > target_year:
            raise ClientYearError("Destination year predates known birth or formation")
        for key, value in source.identity.items():
            if target and key in target.identity:
                excluded[key] = 'destination already has a value'
                continue
            try:
                candidates[key] = _identity_value(key, value, client.kind, target_year)
            except ClientYearError:
                excluded[key] = 'not valid for destination year or client kind'
        # Do not expose the names/values of annual inputs in the transfer plan.
        return TransferPlan(client_id, source_year, target_year, source.revision,
                            target.revision if target else None, candidates, excluded)

    def preview_transfer(self, client_id: str, source_year: int, target_year: int) -> TransferPlan:
        """Read-only suggestions: each field requires target-year confirmation."""
        with self._transaction(write=False):
            return self._plan(client_id, source_year, target_year)

    def apply_transfer(self, client_id: str, source_year: int, target_year: int, *,
                       expected_source_revision: int, expected_target_revision: int | None,
                       confirmed_fields: Iterable[str], reviewer_ref: str) -> TransferReceipt:
        """Commit confirmed identity only, rechecking source/target under write lock.

        The host must obtain authenticated, field-specific target-year confirmation.
        A UUID reviewer reference is an audit pointer, not authentication.
        """
        _uuid(reviewer_ref)
        _revision(expected_source_revision)
        _revision(expected_target_revision)
        if expected_source_revision is None:
            raise ClientYearError('Source revision is required')
        if isinstance(confirmed_fields, (str, bytes)):
            raise ClientYearError('Confirmed fields must be a collection')
        try:
            fields = tuple(confirmed_fields)
        except TypeError:
            raise ClientYearError("Confirmed fields must be a collection") from None
        if (not fields or any(type(k) is not str or k not in IDENTITY_FIELDS for k in fields)
                or len(set(fields)) != len(fields)):
            raise ClientYearError('Select distinct eligible identity fields only')
        with self._transaction():
            plan = self._plan(client_id, source_year, target_year)
            if (plan.source_revision != expected_source_revision or
                    plan.target_revision != expected_target_revision):
                raise Conflict('Transfer preview is stale; review both years again')
            if not set(fields).issubset(plan.candidates):
                raise Conflict('Selected fields are no longer eligible')
            target = self._find(client_id, target_year)
            merged = dict(target.identity) if target else {}
            merged.update({key: plan.candidates[key] for key in fields})
            # Deliberately do not copy any annual data, including carryforwards.
            saved = self._append(client_id, target_year, target, merged,
                                 target.annual if target else {})
            ordered = tuple(sorted(fields))
            receipt = TransferReceipt(str(uuid4()), client_id, source_year, plan.source_revision,
                                      target_year, saved.revision, ordered)
            self.db.execute('INSERT INTO txcy_transfer VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                            (receipt.event_id, client_id, source_year, plan.source_revision,
                             target_year, saved.revision, _dump(ordered), reviewer_ref))
            return receipt

    def transfer_receipts(self, client_id: str) -> tuple[TransferReceipt, ...]:
        self.client(client_id)
        rows = self.db.execute('''SELECT event_id, client_id, source_year, source_revision,
            target_year, target_revision, copied_fields_json FROM txcy_transfer
            WHERE client_id=? ORDER BY target_year, target_revision''', (client_id,))
        return tuple(TransferReceipt(*r[:6], tuple(json.loads(r[6]))) for r in rows)

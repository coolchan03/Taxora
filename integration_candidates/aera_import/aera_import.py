"""Review-gated USD trial-balance bridge. Not a tax calculation or posting engine."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from hashlib import sha256
import json
import re
import sqlite3
from typing import Iterable


class ImportRejected(ValueError):
    """Validation or approval failed; no ledger or active receipt was changed."""


MAX_CENTS = 10**15
KINDS = frozenset({'asset', 'liability', 'equity', 'income', 'expense'})
BALANCE_KINDS = frozenset({'asset', 'liability', 'equity'})


def ident(value: str) -> str:
    if type(value) is not str or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}', value):
        raise ImportRejected('invalid opaque identifier')
    return value


def cents(value: int) -> int:
    if type(value) is not int or abs(value) > MAX_CENTS:
        raise ImportRejected('money must be bounded integer USD cents')
    return value


def digest(value: object) -> str:
    return sha256(canonical(value).encode('utf-8')).hexdigest()


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)


def day(value: str) -> date:
    try:
        if type(value) is not str or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
            raise ValueError
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ImportRejected('date must be ISO YYYY-MM-DD') from exc


def require_unique(values: Iterable[str], message: str) -> None:
    seen = set()
    for value in values:
        if value in seen:
            raise ImportRejected(message)
        seen.add(value)


@dataclass(frozen=True)
class Scope:
    """Trusted destination context; one company, one return, one accounting basis."""
    company_id: str
    client_id: str
    return_id: str
    tax_year: int  # start year, including fiscal or short years
    period_start: str
    period_end: str
    form: str
    basis: str

    def __post_init__(self):
        for value in (self.company_id, self.client_id, self.return_id, self.form):
            ident(value)
        start, end = day(self.period_start), day(self.period_end)
        if (type(self.tax_year) is not int or not 2010 <= self.tax_year <= 9999
                or start.year != self.tax_year or end < start or (end - start).days > 370):
            raise ImportRejected('unsupported or inconsistent return period')
        if self.basis not in ('cash', 'accrual', 'other'):
            raise ImportRejected('explicit book basis required')

    @property
    def key(self) -> str:
        return digest(asdict(self))


@dataclass(frozen=True)
class Row:
    account_id: str
    kind: str
    opening_cents: int
    ending_cents: int
    source_row_id: str
    source_split_ids: tuple[str, ...] = ()

    def __post_init__(self):
        ident(self.account_id)
        ident(self.source_row_id)
        if self.kind not in KINDS:
            raise ImportRejected('unknown book account type')
        cents(self.opening_cents)
        cents(self.ending_cents)
        if self.kind not in BALANCE_KINDS and self.opening_cents != 0:
            raise ImportRejected('income and expense opening balances must be zero')
        if type(self.source_split_ids) is not tuple:
            raise ImportRejected('split identifiers must be immutable')
        for value in self.source_split_ids:
            ident(value)
        require_unique(self.source_split_ids, 'duplicate split identifier within row')

    def normalized(self) -> dict:
        return {**asdict(self), 'source_split_ids': sorted(self.source_split_ids)}


@dataclass(frozen=True)
class Snapshot:
    company_id: str
    snapshot_id: str
    period_start: str
    period_end: str
    basis: str
    currency: str
    stage: str
    rows: tuple[Row, ...]
    schema_version: int = 1

    def __post_init__(self):
        ident(self.company_id)
        ident(self.snapshot_id)
        start, end = day(self.period_start), day(self.period_end)
        if start.year < 2010 or end < start or (end - start).days > 370:
            raise ImportRejected('invalid source period')
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ImportRejected('unsupported bridge schema')
        if self.currency != 'USD' or self.stage != 'adjusted_preclosing':
            raise ImportRejected('only USD adjusted preclosing trial balances are supported')
        if self.basis not in ('cash', 'accrual', 'other'):
            raise ImportRejected('source basis required')
        if type(self.rows) is not tuple or not self.rows or not all(type(r) is Row for r in self.rows):
            raise ImportRejected('nonempty immutable trial balance required')
        require_unique((r.account_id for r in self.rows), 'duplicate account in trial balance')
        require_unique((r.source_row_id for r in self.rows), 'duplicate source row')
        require_unique((s for r in self.rows for s in r.source_split_ids), 'split reused across accounts')
        if sum(r.opening_cents for r in self.rows) != 0:
            raise ImportRejected('opening trial balance is unbalanced')
        if sum(r.ending_cents for r in self.rows) != 0:
            raise ImportRejected('ending trial balance is unbalanced')

    def normalized(self) -> dict:
        return {**asdict(self), 'rows': [r.normalized() for r in sorted(self.rows, key=lambda r: r.account_id)]}

    @property
    def fingerprint(self) -> str:
        return digest(self.normalized())

    @classmethod
    def from_json(cls, raw: str) -> Snapshot:
        """Strict wire boundary; reject unknown keys, duplicate JSON keys and floats."""
        def pairs(items):
            out = {}
            for k, v in items:
                if k in out:
                    raise ImportRejected('duplicate JSON key')
                out[k] = v
            return out

        def bad_number(_):
            raise ImportRejected('noninteger JSON number')

        try:
            if type(raw) is not str or len(raw) > 20_000_000:
                raise ImportRejected('invalid or oversized payload')
            data = json.loads(raw, object_pairs_hook=pairs, parse_float=bad_number, parse_constant=bad_number)
            if type(data) is not dict or type(data.get('rows')) is not list:
                raise ImportRejected('invalid snapshot structure')
            rows = []
            for item in data['rows']:
                if type(item) is not dict or type(item.get('source_split_ids', [])) is not list:
                    raise ImportRejected('invalid source row structure')
                row = dict(item)
                row['source_split_ids'] = tuple(row.get('source_split_ids', []))
                rows.append(Row(**row))
            return cls(**{**data, 'rows': tuple(rows)})
        except ImportRejected:
            raise
        except (TypeError, ValueError, KeyError, RecursionError) as exc:
            raise ImportRejected('malformed snapshot payload') from exc


@dataclass(frozen=True)
class BookTarget:
    """An approved book-workpaper input, NEVER a direct taxable/deductible amount."""
    target_id: str
    kind: str
    sign: int  # +1 debit positive, -1 credit positive; contra balances retain signs

    def __post_init__(self):
        ident(self.target_id)
        if self.kind not in KINDS or type(self.sign) is not int or self.sign not in (-1, 1):
            raise ImportRejected('invalid book target')


@dataclass(frozen=True)
class Mapping:
    account_id: str
    target_id: str

    def __post_init__(self):
        ident(self.account_id)
        ident(self.target_id)


@dataclass(frozen=True)
class Contribution:
    account_id: str
    source_row_id: str
    source_split_ids: tuple[str, ...]
    target_id: str
    opening_cents: int
    ending_cents: int


@dataclass(frozen=True)
class BookTotal:
    target_id: str
    opening_cents: int
    ending_cents: int


@dataclass(frozen=True)
class Preview:
    scope: Scope
    snapshot: Snapshot
    catalog_id: str
    targets: tuple[BookTarget, ...]
    mappings: tuple[Mapping, ...]
    contributions: tuple[Contribution, ...]
    totals: tuple[BookTotal, ...]

    def normalized(self) -> dict:
        return {'scope': asdict(self.scope), 'snapshot': self.snapshot.normalized(),
                'catalog_id': self.catalog_id, 'targets': [asdict(t) for t in self.targets],
                'mappings': [asdict(m) for m in self.mappings],
                'contributions': [asdict(c) for c in self.contributions],
                'totals': [asdict(t) for t in self.totals]}

    @property
    def fingerprint(self) -> str:
        return digest(self.normalized())

    @property
    def book_income_cents(self) -> int:
        return -sum(r.ending_cents for r in self.snapshot.rows if r.kind in ('income', 'expense'))


def prepare(scope: Scope, snapshot: Snapshot, catalog_id: str,
            targets: Iterable[BookTarget], mappings: Iterable[Mapping]) -> Preview:
    """Deterministic, side-effect-free mapping preview; requires every account mapped."""
    if type(scope) is not Scope or type(snapshot) is not Snapshot:
        raise ImportRejected('invalid scope or snapshot')
    if (scope.company_id, scope.period_start, scope.period_end, scope.basis) != (
            snapshot.company_id, snapshot.period_start, snapshot.period_end, snapshot.basis):
        raise ImportRejected('company, period or basis does not match destination')
    ident(catalog_id)
    targets, mappings = tuple(targets), tuple(mappings)
    if not all(type(t) is BookTarget for t in targets) or not all(type(m) is Mapping for m in mappings):
        raise ImportRejected('invalid mapping or catalog entries')
    require_unique((t.target_id for t in targets), 'duplicate target definition')
    require_unique((m.account_id for m in mappings), 'duplicate account mapping')
    by_target = {t.target_id: t for t in targets}
    by_account = {m.account_id: m for m in mappings}
    if set(by_account) != {r.account_id for r in snapshot.rows}:
        raise ImportRejected('missing or unexpected account mapping')
    contributions = []
    totals: dict[str, list[int]] = {}
    for row in sorted(snapshot.rows, key=lambda r: r.account_id):
        target = by_target.get(by_account[row.account_id].target_id)
        if target is None or target.kind != row.kind:
            raise ImportRejected('unknown or incompatible book target')
        opening, ending = row.opening_cents * target.sign, row.ending_cents * target.sign
        contributions.append(Contribution(row.account_id, row.source_row_id,
                                          tuple(sorted(row.source_split_ids)), target.target_id,
                                          opening, ending))
        amounts = totals.setdefault(target.target_id, [0, 0])
        amounts[0] += opening
        amounts[1] += ending
    return Preview(scope, snapshot, catalog_id, tuple(sorted(targets, key=lambda t: t.target_id)),
                   tuple(sorted(mappings, key=lambda m: m.account_id)), tuple(contributions),
                   tuple(BookTotal(k, cents(v[0]), cents(v[1])) for k, v in sorted(totals.items())))


@dataclass(frozen=True)
class Receipt:
    fingerprint: str
    active: bool
    replay: bool
    supersedes: str | None


class ReceiptStore:
    """Reference transactional persistence for synthetic use; use production encrypted store."""
    def __init__(self, connection: sqlite3.Connection):
        if connection.in_transaction:
            raise ImportRejected('receipt store requires an idle connection')
        self.db = connection
        self.db.execute('PRAGMA foreign_keys = ON')
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS bridge_sources (
                company TEXT NOT NULL, snapshot TEXT NOT NULL, fingerprint TEXT NOT NULL,
                PRIMARY KEY(company, snapshot)
            );
            CREATE TABLE IF NOT EXISTS bridge_return_scopes (
                return_id TEXT PRIMARY KEY, scope TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS bridge_receipts (
                fingerprint TEXT PRIMARY KEY, scope TEXT NOT NULL, payload TEXT NOT NULL,
                reviewer TEXT NOT NULL, supersedes TEXT REFERENCES bridge_receipts(fingerprint)
            );
            CREATE TABLE IF NOT EXISTS bridge_active (
                scope TEXT PRIMARY KEY, fingerprint TEXT NOT NULL REFERENCES bridge_receipts(fingerprint)
            );
        ''')

    def current(self, scope: Scope) -> str | None:
        row = self.db.execute('SELECT fingerprint FROM bridge_active WHERE scope=?', (scope.key,)).fetchone()
        return row[0] if row else None

    def accept(self, preview: Preview, *, approved_fingerprint: str, reviewer_id: str,
               expected_current: str | None, allow_replacement: bool = False) -> Receipt:
        """Idempotent import; a new revision requires explicit review and compare-and-swap."""
        ident(reviewer_id)
        if type(preview) is not Preview:
            raise ImportRejected('invalid preview')
        if type(allow_replacement) is not bool:
            raise ImportRejected('replacement flag must be boolean')
        # Rebuild at commit: callers cannot forge computed totals or contribution rows.
        rebuilt = prepare(preview.scope, preview.snapshot, preview.catalog_id, preview.targets, preview.mappings)
        if preview != rebuilt or approved_fingerprint != rebuilt.fingerprint:
            raise ImportRejected('preview changed after review')
        fp, scope, source = rebuilt.fingerprint, rebuilt.scope, rebuilt.snapshot
        if self.db.in_transaction:
            raise ImportRejected('receipt acceptance requires an idle connection')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            binding = self.db.execute('SELECT scope FROM bridge_return_scopes WHERE return_id=?',
                                      (scope.return_id,)).fetchone()
            if binding and binding[0] != scope.key:
                raise ImportRejected('return already bound to a different import scope')
            active = self.current(scope)
            old_source = self.db.execute('SELECT fingerprint FROM bridge_sources WHERE company=? AND snapshot=?',
                                         (source.company_id, source.snapshot_id)).fetchone()
            if old_source and old_source[0] != source.fingerprint:
                raise ImportRejected('source snapshot ID reused with different content')
            existing = self.db.execute('SELECT supersedes FROM bridge_receipts WHERE fingerprint=?', (fp,)).fetchone()
            if existing:
                # Retrying historical imports never reactivates an old snapshot.
                self.db.commit()
                return Receipt(fp, active == fp, True, existing[0])
            if active != expected_current:
                raise ImportRejected('active import changed since preview; refresh and review')
            if active is not None and not allow_replacement:
                raise ImportRejected('replacement requires explicit approval')
            self.db.execute('INSERT OR IGNORE INTO bridge_return_scopes VALUES (?,?)', (scope.return_id, scope.key))
            self.db.execute('INSERT OR IGNORE INTO bridge_sources VALUES (?,?,?)',
                            (source.company_id, source.snapshot_id, source.fingerprint))
            self.db.execute('INSERT INTO bridge_receipts VALUES (?,?,?,?,?)',
                            (fp, scope.key, canonical(rebuilt.normalized()), reviewer_id, active))
            self.db.execute('INSERT INTO bridge_active VALUES (?,?) ON CONFLICT(scope) DO UPDATE SET fingerprint=excluded.fingerprint',
                            (scope.key, fp))
            self.db.commit()
            return Receipt(fp, True, False, active)
        except BaseException:
            self.db.rollback()
            raise


@dataclass(frozen=True)
class TaxDifference:
    """Reviewed net income difference; not a journal entry or computed tax liability."""
    adjustment_id: str
    source_account_id: str
    evidence_id: str
    classification: str
    income_delta_cents: int
    reviewer_id: str
    import_fingerprint: str

    def __post_init__(self):
        for value in (self.adjustment_id, self.source_account_id, self.evidence_id, self.reviewer_id):
            ident(value)
        if self.classification not in ('permanent', 'temporary'):
            raise ImportRejected('reviewed difference classification required')
        if not cents(self.income_delta_cents):
            raise ImportRejected('zero adjustment is not a tax difference')
        if type(self.import_fingerprint) is not str or not re.fullmatch(r'[0-9a-f]{64}', self.import_fingerprint):
            raise ImportRejected('adjustment requires reviewed import fingerprint')


@dataclass(frozen=True)
class ReconciliationPreview:
    import_fingerprint: str
    book_income_cents: int
    permanent_delta_cents: int
    temporary_delta_cents: int
    reconciled_income_cents: int
    differences: tuple[TaxDifference, ...]


def reconcile(preview: Preview, store: ReceiptStore,
              differences: Iterable[TaxDifference]) -> ReconciliationPreview:
    """Separate tax-only workpaper overlay; never mutates a book amount or receipt."""
    rebuilt = prepare(preview.scope, preview.snapshot, preview.catalog_id, preview.targets, preview.mappings)
    if preview != rebuilt or store.current(preview.scope) != preview.fingerprint:
        raise ImportRejected('tax differences require the current approved book preview')
    items = tuple(differences)
    if not all(type(d) is TaxDifference for d in items):
        raise ImportRejected('invalid tax difference')
    require_unique((d.adjustment_id for d in items), 'duplicate tax adjustment')
    require_unique((d.evidence_id for d in items), 'duplicate difference evidence')
    accounts = {r.account_id for r in preview.snapshot.rows}
    for d in items:
        if d.import_fingerprint != preview.fingerprint or d.source_account_id not in accounts:
            raise ImportRejected('stale or unrelated tax difference')
    permanent = cents(sum(d.income_delta_cents for d in items if d.classification == 'permanent'))
    temporary = cents(sum(d.income_delta_cents for d in items if d.classification == 'temporary'))
    book = cents(preview.book_income_cents)
    return ReconciliationPreview(preview.fingerprint, book, permanent, temporary,
                                 cents(book + permanent + temporary),
                                 tuple(sorted(items, key=lambda d: d.adjustment_id)))

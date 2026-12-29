"""2025 federal K-1 source-to-workpaper links, not a tax calculation engine."""
from taxora.diagnostics import DiagnosticError
from dataclasses import dataclass, replace
from hashlib import sha256
from types import MappingProxyType
import json
import re


class LinkError(DiagnosticError):
    """Safe error code only; never interpolates taxpayer data."""
    default_form = 'Schedule K-1 links'
    default_fix = 'Supply the required 2025 K-1 link identity fields named in the message, then retry.'


def require(condition, code):
    if not condition:
        raise LinkError(code)


def identifier(value):
    # Existing symbolic opaque IDs and canonical UUID4 IDs from the
    # immutable client/return store. Raw SSNs, EINs and arbitrary numbers
    # remain invalid. UUIDs are not converted or case-normalized.
    require(type(value) is str and (
        re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_-]{2,79}', value) or
        re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}', value)),
        'INVALID_OPAQUE_ID')
    return value


def cents(value):
    require(type(value) is int and abs(value) <= 10**18, 'INVALID_CENTS')
    return value


def revision(value):
    require(type(value) is int and value >= 1, 'INVALID_REVISION')
    return value


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                             ensure_ascii=True).encode('ascii')).hexdigest()


# Canonical workpaper categories, NOT direct Form 1040 postings. Qualified
# dividends are a subset of ordinary dividends; guaranteed total is informational.
COMMON = {'1': 'ordinary_business', '2': 'rental_real_estate', '3': 'other_rental'}
BOXES = MappingProxyType({
    '1065': MappingProxyType({**COMMON, '4a': 'guaranteed_services',
        '4b': 'guaranteed_capital', '4c': 'guaranteed_total', '5': 'interest',
        '6a': 'ordinary_dividends', '6b': 'qualified_dividends', '7': 'royalties',
        '8': 'short_term_gain', '9a': 'long_term_gain'}),
    '1120S': MappingProxyType({**COMMON, '4': 'interest', '5a': 'ordinary_dividends',
        '5b': 'qualified_dividends', '6': 'royalties', '7': 'short_term_gain',
        '8a': 'long_term_gain'})})
NONNEGATIVE = frozenset({'interest', 'ordinary_dividends', 'qualified_dividends',
                        'guaranteed_services', 'guaranteed_capital', 'guaranteed_total'})


@dataclass(frozen=True)
class Key:
    issuer: str
    owner: str
    form: str
    year: int

    def __post_init__(self):
        identifier(self.issuer)
        identifier(self.owner)
        require(self.issuer != self.owner, 'SELF_LINK')
        require(type(self.form) is str and self.form in BOXES, 'UNSUPPORTED_FORM')
        require(type(self.year) is int and self.year == 2025, 'UNSUPPORTED_YEAR')

    def serial(self):
        return [self.issuer, self.owner, self.form, self.year]


@dataclass(frozen=True)
class Source:
    key: Key
    return_id: str
    document_id: str
    revision: int
    # Each row is (box or box:code, amount cents or None, evidence reference).
    fields: tuple
    statements: tuple = ()  # opaque references to retained attachments
    calendar_year: bool = True
    owner_type: str = 'individual'
    origin: str = 'linked'  # external source uses the same canonical economic key

    def __post_init__(self):
        require(isinstance(self.key, Key), 'INVALID_KEY')
        identifier(self.return_id)
        identifier(self.document_id)
        revision(self.revision)
        require(self.calendar_year is True, 'UNSUPPORTED_FISCAL_OR_SHORT_YEAR')
        require(self.owner_type == 'individual', 'UNSUPPORTED_OWNER_TYPE')
        require(self.origin in ('linked', 'external'), 'INVALID_ORIGIN')
        require(type(self.fields) is tuple and self.fields, 'MISSING_FIELDS')
        require(type(self.statements) is tuple, 'INVALID_STATEMENTS')
        for ref in self.statements:
            identifier(ref)
        require(len(set(self.statements)) == len(self.statements), 'DUPLICATE_STATEMENT')
        seen = set()
        amounts = {}
        for row in self.fields:
            require(type(row) is tuple and len(row) == 3, 'INVALID_FIELD')
            box, amount, evidence = row
            require(type(box) is str and re.fullmatch(r'[1-9][0-9]?[a-z]?(?::[A-Z]{1,3})?', box),
                    'INVALID_BOX')
            require(box not in seen, 'DUPLICATE_BOX')
            seen.add(box)
            identifier(evidence)
            if amount is not None:
                cents(amount)
                category = BOXES[self.key.form].get(box)
                require(category not in NONNEGATIVE or amount >= 0, 'NEGATIVE_INCOME_BOX')
                amounts[category] = amount
        ordinary = amounts.get('ordinary_dividends')
        qualified = amounts.get('qualified_dividends')
        require(qualified is None or ordinary is not None and qualified <= ordinary,
                'QUALIFIED_DIVIDENDS_NOT_SUBSET')
        if self.key.form == '1065' and any(x in amounts for x in
                ('guaranteed_services', 'guaranteed_capital', 'guaranteed_total')):
            total = amounts.get('guaranteed_total')
            require(total is not None and total == amounts.get('guaranteed_services', 0)
                    + amounts.get('guaranteed_capital', 0), 'GUARANTEED_TOTAL_MISMATCH')

    @property
    def fingerprint(self):
        return digest([self.key.serial(), self.return_id, self.document_id, self.revision,
                       sorted(self.fields), sorted(self.statements), self.origin,
                       self.calendar_year, self.owner_type])


@dataclass(frozen=True)
class WorkpaperLine:
    box: str
    category: str
    amount_cents: int | None
    evidence: str
    requires_tax_treatment: bool


@dataclass(frozen=True)
class Entry:
    source: Source
    reviewer: str
    lines: tuple
    # Never claim a complete tax result or permission to post directly.
    disposition: str = 'reviewed_source_only'

    @property
    def needs_special_review(self):
        return bool(self.source.statements or any(x.requires_tax_treatment for x in self.lines))


@dataclass(frozen=True)
class Destination:
    return_id: str
    # One 1040 may include two distinct individuals, not two copies of one K-1.
    owners: tuple
    year: int
    revision: int = 1
    entries: tuple = ()

    def __post_init__(self):
        identifier(self.return_id)
        revision(self.revision)
        require(type(self.year) is int and self.year == 2025, 'UNSUPPORTED_YEAR')
        require(type(self.owners) is tuple and 1 <= len(self.owners) <= 2, 'INVALID_OWNERS')
        for owner in self.owners:
            identifier(owner)
        require(len(set(self.owners)) == len(self.owners), 'DUPLICATE_OWNER')
        require(type(self.entries) is tuple, 'INVALID_ENTRIES')
        keys = set()
        doc_ids = set()
        for entry in self.entries:
            require(isinstance(entry, Entry) and isinstance(entry.source, Source), 'INVALID_ENTRY')
            source = entry.source
            require(source.key.owner in self.owners and source.key.year == self.year,
                    'WRONG_DESTINATION')
            require(source.return_id != self.return_id, 'SELF_RETURN_LINK')
            identifier(entry.reviewer)
            require(entry.lines == workpaper_lines(source) and
                    entry.disposition == 'reviewed_source_only', 'INVALID_WORKPAPER')
            require(source.key not in keys and source.document_id not in doc_ids,
                    'DUPLICATE_SOURCE')
            keys.add(source.key)
            doc_ids.add(source.document_id)


def workpaper_lines(source):
    mapping = BOXES[source.key.form]
    return tuple(WorkpaperLine(box, mapping.get(box, 'unsupported_box'), amount, evidence,
              # Even recognized amounts require tax treatment beyond source transfer;
              # unknown codes and statements must never disappear into a zero default.
              True) for box, amount, evidence in sorted(source.fields))


@dataclass(frozen=True)
class Approval:
    destination_id: str
    destination_revision: int
    source_fingerprint: str
    reviewer: str
    replace_existing: bool = False


def approve(destination, source, reviewer, *, replace_existing=False):
    """Host invokes only after authenticated preparer compares retained source."""
    identifier(reviewer)
    require(type(replace_existing) is bool, 'INVALID_REPLACE_FLAG')
    return Approval(destination.return_id, destination.revision, source.fingerprint,
                    reviewer, replace_existing)


def transfer(destination, source, approval, *, current_source_fingerprint):
    """Return a new immutable state; host must save with transactional CAS."""
    require(source.key.owner in destination.owners and source.key.year == destination.year,
            'WRONG_DESTINATION')
    require(source.return_id != destination.return_id, 'SELF_RETURN_LINK')
    require(current_source_fingerprint == source.fingerprint, 'STALE_SOURCE')
    require(isinstance(approval, Approval), 'MISSING_APPROVAL')
    identifier(approval.reviewer)
    require(type(approval.replace_existing) is bool, 'INVALID_REPLACE_FLAG')
    require(approval.destination_id == destination.return_id and
            approval.destination_revision == destination.revision and
            approval.source_fingerprint == source.fingerprint, 'STALE_APPROVAL')
    old = next((e for e in destination.entries if e.source.key == source.key), None)
    for entry in destination.entries:
        require(entry.source.document_id != source.document_id or entry is old,
                'DOCUMENT_ALREADY_LINKED')
    if old is not None:
        if old.source.fingerprint == source.fingerprint:
            return destination
        require(approval.replace_existing, 'EXPLICIT_REPLACEMENT_REQUIRED')
        if (source.return_id, source.origin) == (old.source.return_id, old.source.origin):
            require(source.revision > old.source.revision, 'NONINCREASING_SOURCE_REVISION')
        else:
            # No automatic change of source system or issuer return identity.
            raise LinkError('SOURCE_IDENTITY_CONFLICT')
    entry = Entry(source, approval.reviewer, workpaper_lines(source))
    entries = tuple(e for e in destination.entries if e is not old) + (entry,)
    return replace(destination, revision=destination.revision + 1, entries=entries)


def check_current(destination, expected_sources):
    """Compare against authoritative current roster of Sources for this return.

    Return safe issue tuples (code, opaque Key); do not auto-delete or repost.
    Host blocks finalized tax review until all changes are resolved.
    """
    current = {}
    for source in expected_sources:
        require(source.key.owner in destination.owners and source.key.year == destination.year,
                'WRONG_DESTINATION')
        require(source.key not in current, 'DUPLICATE_EXPECTED_SOURCE')
        current[source.key] = source.fingerprint
    linked = {entry.source.key: entry.source.fingerprint for entry in destination.entries}
    issues = []
    for key in sorted(set(current) | set(linked), key=lambda k: k.serial()):
        if key not in current:
            issues.append(('SOURCE_REMOVED', key))
        elif key not in linked:
            issues.append(('SOURCE_NOT_TRANSFERRED', key))
        elif current[key] != linked[key]:
            issues.append(('SOURCE_CHANGED', key))
    return tuple(issues)


def reconcile_allocations(issuer, form, year, expected_owners, sources, schedule_k):
    """Validate independently prepared owner allocations against selected K totals.

    schedule_k maps covered K-1 box identifiers to explicit integer-cent totals
    normalized by the issuer adapter. Require explicit values for each reconciled
    box for every owner. No percentage-based allocation or rounding is inferred.
    Return (box, expected, actual) discrepancies; empty is only a scoped match.
    """
    identifier(issuer)
    require(type(form) is str and form in BOXES, 'UNSUPPORTED_FORM')
    require(type(year) is int and year == 2025, 'UNSUPPORTED_YEAR')
    owners = tuple(expected_owners)
    for owner in owners:
        identifier(owner)
    require(bool(owners) and len(set(owners)) == len(owners), 'INVALID_ROSTER')
    require(isinstance(schedule_k, dict) and bool(schedule_k), 'MISSING_SCHEDULE_K')
    for box, total in schedule_k.items():
        require(box in BOXES[form], 'UNSUPPORTED_RECONCILIATION_BOX')
        cents(total)
    by_owner = {}
    source_return = None
    docs = set()
    for source in sources:
        key = source.key
        require((key.issuer, key.form, key.year) == (issuer, form, year), 'WRONG_ISSUER')
        require(source.origin == 'linked', 'NOT_ISSUER_ALLOCATION')
        require(key.owner in owners and key.owner not in by_owner, 'INVALID_OWNER_ALLOCATION')
        require(source.document_id not in docs, 'DUPLICATE_SOURCE')
        docs.add(source.document_id)
        if source_return is None:
            source_return = (source.return_id, source.revision)
        require(source_return == (source.return_id, source.revision), 'MIXED_ISSUER_REVISION')
        by_owner[key.owner] = {box: amount for box, amount, _ in source.fields}
    require(set(by_owner) == set(owners), 'INCOMPLETE_OWNER_ROSTER')
    discrepancies = []
    for box, expected in sorted(schedule_k.items()):
        values = [by_owner[owner].get(box) for owner in owners]
        require(all(v is not None for v in values), 'MISSING_ALLOCATION_AMOUNT')
        actual = sum(values)
        if actual != expected:
            discrepancies.append((box, expected, actual))
    return tuple(discrepancies)

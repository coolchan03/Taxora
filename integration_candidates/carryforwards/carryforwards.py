"""Offline carryforward continuity candidate; all money is nonnegative integer cents.

No implicit eligibility, tax limit, ordering, ownership transfer, or carryback rules.
A trusted preparation/review adapter must supply those determinations.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re


class ContinuityError(ValueError):
    """Input cannot be accepted into the reviewed carryforward chain."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ContinuityError(message)


def token(value: str) -> None:
    require(type(value) is str and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,159}", value)),
            "Expected a bounded opaque identifier")


def digest_value(value: str) -> None:
    require(type(value) is str and bool(re.fullmatch(r"[a-f0-9]{64}", value)),
            "Expected a SHA-256 digest")


def year(value: int, minimum: int = 2010) -> None:
    require(type(value) is int and minimum <= value <= 9999, "Invalid tax year")


def cents(value: int, *, positive: bool = False) -> None:
    require(type(value) is int and (value > 0 if positive else value >= 0),
            "Expected exact nonnegative integer cents (positive where required)")


def fingerprint(value: object) -> str:
    return hashlib.sha256(json.dumps(asdict(value), sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True, allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class Scope:
    owner_id: str  # permanent internal taxpayer/entity identifier, not SSN/EIN
    jurisdiction: str  # canonical identifier from Taxora's jurisdiction registry
    tax_basis: str  # e.g. regular or AMT; never combine implicitly

    def __post_init__(self) -> None:
        for item in (self.owner_id, self.jurisdiction, self.tax_basis):
            token(item)


@dataclass(frozen=True)
class Evidence:
    document_sha256: str
    field_id: str  # unique location in that document or reviewed calculation receipt
    approval_id: str  # external approval receipt; NOT self-authenticating

    def __post_init__(self) -> None:
        digest_value(self.document_sha256)
        token(self.field_id)
        token(self.approval_id)

    @property
    def locator(self) -> tuple[str, str]:
        return self.document_sha256, self.field_id


@dataclass(frozen=True)
class Lot:
    lot_id: str
    scope: Scope
    category: str  # precise kind, e.g. capital.short, capital.long, credit.6765
    activity_id: str  # must identify activity/credit pool or explicit unallocated pool
    origin_year: int
    amount: int  # reviewed unused balance at creation/checkpoint, not gross loss
    last_eligible_year: int | None  # None only after affirmative no-expiry review
    expiry_review_id: str
    evidence: Evidence

    def __post_init__(self) -> None:
        for item in (self.lot_id, self.category, self.activity_id, self.expiry_review_id):
            token(item)
        require(isinstance(self.scope, Scope) and isinstance(self.evidence, Evidence),
                "Invalid lot scope/evidence")
        year(self.origin_year, 1)  # old provenance allowed, not pre-2010 return calculation
        cents(self.amount, positive=True)
        if self.last_eligible_year is not None:
            year(self.last_eligible_year, 1)
            require(self.last_eligible_year >= self.origin_year, "Expiry precedes origin")


@dataclass(frozen=True)
class Opening:
    scope: Scope
    first_year: int
    lots: tuple[Lot, ...]
    evidence: Evidence  # reviewed complete opening inventory, including explicit empty

    def __post_init__(self) -> None:
        year(self.first_year)
        require(isinstance(self.scope, Scope) and isinstance(self.evidence, Evidence),
                "Invalid opening scope/evidence")
        require(type(self.lots) is tuple and all(isinstance(x, Lot) for x in self.lots),
                "Opening lots must be immutable")


@dataclass(frozen=True)
class Movement:
    lot_id: str
    used: int
    downward_adjustment: int  # reviewed reduction; not an automatic tax deduction
    expired: int  # residual removed after final eligible year's use
    closing: int
    evidence: Evidence

    def __post_init__(self) -> None:
        token(self.lot_id)
        for amount in (self.used, self.downward_adjustment, self.expired, self.closing):
            cents(amount)
        require(isinstance(self.evidence, Evidence), "Movement evidence required")


@dataclass(frozen=True)
class YearClose:
    scope: Scope
    tax_year: int
    previous_digest: str
    return_revision: str  # content/revision ID from the authoritative return store
    movements: tuple[Movement, ...]  # one explicit row for EVERY opening lot
    new_lots: tuple[Lot, ...]  # reviewed unused current-year amounts only
    evidence: Evidence  # approval of complete closing inventory and legal calculations

    def __post_init__(self) -> None:
        year(self.tax_year)
        digest_value(self.previous_digest)
        token(self.return_revision)
        require(isinstance(self.scope, Scope) and isinstance(self.evidence, Evidence),
                "Invalid close scope/evidence")
        require(type(self.movements) is tuple and all(isinstance(x, Movement) for x in self.movements),
                "Movements must be immutable")
        require(type(self.new_lots) is tuple and all(isinstance(x, Lot) for x in self.new_lots),
                "New lots must be immutable")


@dataclass(frozen=True)
class Balance:
    lot: Lot
    remaining: int


@dataclass(frozen=True)
class Inventory:
    scope: Scope
    next_year: int
    predecessor_digest: str
    balances: tuple[Balance, ...]

    def totals(self) -> dict[tuple[str, str], int]:
        """Never add dollar credits to loss deductions, or mix activity pools."""
        result: dict[tuple[str, str], int] = {}
        for item in self.balances:
            key = item.lot.category, item.lot.activity_id
            result[key] = result.get(key, 0) + item.remaining
        return result


def replay(opening: Opening, closes: tuple[YearClose, ...] = ()) -> Inventory:
    """Validate the entire contiguous chain; fail closed without mutating inputs.

    Persist the authoritative history and compare its revision atomically in the host.
    A revised predecessor invalidates all dependent closes until they are reviewed again.
    """
    require(isinstance(opening, Opening), "Reviewed opening checkpoint required")
    require(type(closes) is tuple and all(isinstance(x, YearClose) for x in closes),
            "Closes must be immutable")
    used_ids: set[str] = set()
    seen_evidence: set[tuple[str, str]] = set()
    active: dict[str, Balance] = {}

    def register_evidence(evidence: Evidence) -> None:
        require(evidence.locator not in seen_evidence, "Duplicate evidence locator")
        seen_evidence.add(evidence.locator)

    def add_lot(lot: Lot, first_use_year: int) -> None:
        require(lot.scope == opening.scope, "Cross-scope lot rejected")
        require(lot.lot_id not in used_ids, "Duplicate or retired lot identifier")
        require(lot.origin_year < first_use_year, "Future/current origin in opening inventory")
        require(lot.last_eligible_year is None or lot.last_eligible_year >= first_use_year,
                "Expired lot cannot enter opening inventory")
        register_evidence(lot.evidence)
        used_ids.add(lot.lot_id)
        active[lot.lot_id] = Balance(lot, lot.amount)

    register_evidence(opening.evidence)
    for lot in opening.lots:
        add_lot(lot, opening.first_year)
    expected_year = opening.first_year
    previous = fingerprint(opening)

    for close in closes:
        require(close.scope == opening.scope, "Cross-scope close rejected")
        require(close.tax_year == expected_year, "Missing, duplicate or out-of-order year")
        require(close.tax_year < 9999, "Next tax year out of range")
        require(close.previous_digest == previous, "Stale or amended predecessor")
        register_evidence(close.evidence)
        rows = {m.lot_id: m for m in close.movements}
        require(len(rows) == len(close.movements), "Duplicate movement for a lot")
        require(rows.keys() == active.keys(), "Missing or unknown opening lot movement")
        next_active: dict[str, Balance] = {}
        for lot_id, item in active.items():
            movement = rows[lot_id]
            register_evidence(movement.evidence)
            require(movement.used + movement.downward_adjustment + movement.expired +
                    movement.closing == item.remaining, "Opening/closing amount mismatch")
            last = item.lot.last_eligible_year
            require(last is None or last >= expected_year, "Expired lot in current inventory")
            if last == expected_year:
                require(movement.closing == 0, "Residual at expiry must be explicitly removed")
            else:
                require(movement.expired == 0, "Premature expiration")
            if movement.closing:
                next_active[lot_id] = Balance(item.lot, movement.closing)
        active = next_active
        for lot in close.new_lots:
            require(lot.origin_year == expected_year, "New lot must arise in closing year")
            add_lot(lot, expected_year + 1)
        previous = fingerprint(close)
        expected_year += 1

    return Inventory(opening.scope, expected_year, previous,
                     tuple(active[key] for key in sorted(active)))


@dataclass(frozen=True)
class CreditRollforward2025:
    """Narrow 2025 Form 3800 Part IV row check; no carryback or upward adjustment.

    This verifies arithmetic after eligibility, classification, ordering and limits
    have been established elsewhere. It is not a general business credit calculator.
    """
    passive_after_limit: int
    nonpassive: int
    applied: int
    downward_adjustment: int
    reported_next_year: int
    carryback_included: bool
    upward_adjustment_included: bool

    def validate(self) -> int:
        for amount in (self.passive_after_limit, self.nonpassive, self.applied,
                       self.downward_adjustment, self.reported_next_year):
            cents(amount)
        require(self.carryback_included is False and self.upward_adjustment_included is False,
                "Carrybacks and upward adjustments require a separate reviewed workflow")
        remaining = self.passive_after_limit + self.nonpassive - self.applied - self.downward_adjustment
        require(remaining >= 0, "Credit usage and reductions exceed available amount")
        require(remaining == self.reported_next_year, "Form 3800 carryforward mismatch")
        return remaining


def capital_loss_2024_to_2025(*, short_net: int, long_net: int, taxable_income: int,
                              deduction: int, filing_status: str,
                              standard_case_confirmed: bool) -> tuple[int, int]:
    """2025 Schedule D prior-year worksheet, ordinary resident Form 1040 only.

    All inputs cents; net gains positive, net losses negative. Deduction positive.
    taxable_income is unclamped 2024 taxable income after the allowable deduction.
    Adapter must exclude changed ownership/status, death, debt attribute reduction,
    AMT, section 1256 carrybacks and other special cases before calling.
    """
    require(standard_case_confirmed is True, "Special cases require separate review")
    for value in (short_net, long_net, taxable_income):
        require(type(value) is int, "Expected signed integer cents")
    cents(deduction)
    require(filing_status in ("single", "mfj", "mfs", "hoh", "qss"), "Unsupported filing status")
    net_loss = max(0, -(short_net + long_net))
    cap = 150_000 if filing_status == "mfs" else 300_000
    require(deduction == min(net_loss, cap), "Deduction conflicts with Schedule D annual limit")
    absorbed = min(deduction, max(0, taxable_income + deduction))
    short_loss = max(0, -short_net)
    short_remaining = max(0, short_loss - absorbed - max(0, long_net))
    long_remaining = max(0, max(0, -long_net) - max(0, short_net) - max(0, absorbed - short_loss))
    require(short_remaining + long_remaining == net_loss - absorbed, "Capital loss continuity mismatch")
    return short_remaining, long_remaining

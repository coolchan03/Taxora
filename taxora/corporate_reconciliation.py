"""Independent 2025 Form 1120 Schedule L and M-1 reconciliation candidate.

Amounts are integer cents; no rounding, tax treatment inference or filing.
See README for source, scope and adapter requirements.
"""
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping, Optional, Tuple
from taxora.diagnostics import DiagnosticError, make

YEAR = 2025
FORM = "1120"
SOURCE = "https://www.irs.gov/pub/irs-prior/f1120--2025.pdf#page=6"
ASSET_LINES = ("1", "2a", "2b", "3", "4", "5", "6", "7", "8", "9",
               "10a", "10b", "11a", "11b", "12", "13a", "13b", "14")
LIABILITY_LINES = ("16", "17", "18", "19", "20", "21", "22a", "22b",
                   "23", "24", "25", "26", "27")
CONTRA_LINES = frozenset(("2b", "10b", "11b", "13b", "27"))
L_FIELDS = frozenset(ASSET_LINES + LIABILITY_LINES)
M_FIELDS = ("2", "3", "4", "5a", "5b", "5c", "5other", "7interest",
            "7other", "8a", "8b", "8other")
STATEMENT_LINES = frozenset(("6", "9", "14", "18", "21", "24", "26"))


class InputError(DiagnosticError):
    """Invalid or incomplete input; never a calculated zero."""


def _refused(line, message):
    raise InputError(make("blocker", "Form 1120", line, message,
                          "Correct the reviewed reconciliation input and recalculate."))


class Difference(str, Enum):
    TEMPORARY = "temporary"
    PERMANENT = "permanent"
    REVIEW = "unclassified"


class M1Mode(str, Enum):
    STANDALONE = "standalone_m1"
    WITH_M3_PART_I = "m1_with_m3_part_i"
    NOT_APPLICABLE = "not_applicable"
    M3_FULL = "m3_full"


def _money(value: int, field: str) -> int:
    if type(value) is not int:  # bool, float, Decimal and None are invalid
        _refused(field, f"{field}: explicit integer cents required")
    return value


def _ref(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        _refused(field, f"{field}: nonblank opaque source reference required")
    return value


def _keys(mapping: Mapping, expected, field: str) -> None:
    if not isinstance(mapping, Mapping) or set(mapping) != set(expected):
        # Never echo caller-supplied unknown keys (possibly sensitive).
        _refused(field, f"{field}: missing or unknown field identifiers")


@dataclass(frozen=True)
class Amount:
    cents: int
    source_ref: str

    def __post_init__(self):
        _money(self.cents, "amount")
        _ref(self.source_ref, "amount")


@dataclass(frozen=True)
class BalanceSheet:
    """Mapped book balances, not tax basis. Contra inputs are positive magnitudes."""
    balances: Mapping[str, Amount]
    book_total_assets: Amount
    book_total_liabilities_equity: Amount

    def __post_init__(self):
        _keys(self.balances, L_FIELDS, "Schedule L")
        for line, value in self.balances.items():
            if not isinstance(value, Amount):
                _refused(f"Schedule L {line}", f"Schedule L {line}: amount required")
            if line in CONTRA_LINES and value.cents < 0:
                _refused(f"Schedule L {line}", f"Schedule L {line}: contra magnitude must be nonnegative")
        if not isinstance(self.book_total_assets, Amount) or not isinstance(
            self.book_total_liabilities_equity, Amount
        ):
            _refused("Schedule L", "Schedule L: independent book totals required")
        object.__setattr__(self, "balances", MappingProxyType(dict(self.balances)))


@dataclass(frozen=True)
class Adjustment:
    """A reviewed allocation to one M-1 line; signed cents follow line direction.

    Signed reversals are permitted, not silently converted to absolute values.
    Allocation IDs must be unique across the M-1. Source refs may repeat, e.g.
    separate book and tax depreciation allocations from one asset workpaper.
    """
    allocation_id: str
    amount: Amount
    difference: Difference

    def __post_init__(self):
        _ref(self.allocation_id, "allocation ID")
        if not isinstance(self.amount, Amount):
            _refused("Schedule M-1", "adjustment: amount required")
        if not isinstance(self.difference, Difference):
            _refused("Schedule M-1", "adjustment: difference classification required")


@dataclass(frozen=True)
class ReconciliationInput:
    year: int
    form: str
    book_snapshot_ref: str
    applicability_ref: str
    mode: M1Mode
    opening: BalanceSheet
    closing: BalanceSheet
    book_net_income: Amount
    adjustments: Mapping[str, Tuple[Adjustment, ...]]
    return_line_28: Amount
    return_item_d: Amount
    schedule_k_item_9: Amount
    m3_part_i_line_11: Optional[Amount] = None

    def __post_init__(self):
        if type(self.year) is not int or self.year != YEAR or self.form != FORM:
            _refused("header", "Only 2025 Form 1120 is supported by this package")
        _ref(self.book_snapshot_ref, "book snapshot")
        _ref(self.applicability_ref, "applicability decision")
        if self.mode not in (M1Mode.STANDALONE, M1Mode.WITH_M3_PART_I) or not isinstance(self.mode, M1Mode):
            _refused("Schedule M-1", "A verified applicable M-1 mode is required")
        if not isinstance(self.opening, BalanceSheet) or not isinstance(self.closing, BalanceSheet):
            _refused("Schedule L", "Both Schedule L periods required")
        for value in (self.book_net_income, self.return_line_28, self.return_item_d,
                      self.schedule_k_item_9):
            if not isinstance(value, Amount):
                _refused("Form 1120", "Independent book and return amounts required")
        if self.mode == M1Mode.WITH_M3_PART_I:
            if not isinstance(self.m3_part_i_line_11, Amount):
                _refused("Schedule M-3 line 11", "M-3 Part I line 11 required")
        elif self.m3_part_i_line_11 is not None:
            _refused("Schedule M-3 line 11", "M-3 Part I line 11 conflicts with standalone M-1")
        _keys(self.adjustments, M_FIELDS, "Schedule M-1")
        ids = set()
        copy = {}
        for line in M_FIELDS:
            entries = self.adjustments[line]
            if not isinstance(entries, (list, tuple)):
                _refused(f"M-1 {line}", f"M-1 {line}: explicit list required (empty means confirmed zero)")
            copy[line] = tuple(entries)
            for entry in entries:
                if not isinstance(entry, Adjustment):
                    _refused(f"M-1 {line}", f"M-1 {line}: adjustment required")
                if entry.allocation_id in ids:
                    _refused("Schedule M-1", "Duplicate M-1 adjustment allocation ID")
                ids.add(entry.allocation_id)
        object.__setattr__(self, "adjustments", MappingProxyType(copy))


@dataclass(frozen=True)
class Issue:
    code: str
    field: str
    blocking: bool = True
    difference_cents: Optional[int] = None


@dataclass(frozen=True)
class Result:
    opening_lines: Mapping[str, int]
    closing_lines: Mapping[str, int]
    m1_lines: Mapping[str, int]
    difference_totals: Mapping[Difference, int]
    issues: Tuple[Issue, ...]
    required_l_statements: Tuple[str, ...]
    authority: str = SOURCE

    @property
    def reconciled(self) -> bool:
        """Component check only; not whole-return completion or filing approval."""
        return not any(issue.blocking for issue in self.issues)


def _schedule_l(sheet: BalanceSheet) -> dict:
    lines = {line: amount.cents for line, amount in sheet.balances.items()}
    def net_total(fields):
        return sum(-lines[line] if line in CONTRA_LINES else lines[line] for line in fields)
    lines["15"] = net_total(ASSET_LINES)
    lines["28"] = net_total(LIABILITY_LINES)
    # Useful calculated net amounts for the adapter (not extra form lines).
    for gross, contra in (("2a", "2b"), ("10a", "10b"), ("11a", "11b"), ("13a", "13b")):
        lines[f"net_{gross[:-1]}"] = lines[gross] - lines[contra]
    lines["22"] = lines["22a"] + lines["22b"]
    return lines


def reconcile(data: ReconciliationInput) -> Result:
    if not isinstance(data, ReconciliationInput):
        _refused("Form 1120", "ReconciliationInput required")
    opening = _schedule_l(data.opening)
    closing = _schedule_l(data.closing)
    issues = []

    def compare(code, field, calculated, expected):
        difference = calculated - expected
        if difference:
            issues.append(Issue(code, field, difference_cents=difference))

    for name, sheet, lines in (("opening", data.opening, opening),
                               ("closing", data.closing, closing)):
        compare("L_UNBALANCED", f"L.{name}.15/28", lines["15"], lines["28"])
        compare("L_BOOK_ASSETS_MISMATCH", f"L.{name}.15", lines["15"], sheet.book_total_assets.cents)
        compare("L_BOOK_EQUITY_MISMATCH", f"L.{name}.28", lines["28"],
                sheet.book_total_liabilities_equity.cents)
    compare("L_ITEM_D_MISMATCH", "1120.item_D", closing["15"], data.return_item_d.cents)

    # Ordinary Form 1120 M-1 line arithmetic. No inferred tax deductions.
    m = {line: sum(a.amount.cents for a in data.adjustments[line]) for line in M_FIELDS}
    m["1"] = data.book_net_income.cents
    m["5"] = sum(m[k] for k in ("5a", "5b", "5c", "5other"))
    m["6"] = sum(m[k] for k in ("1", "2", "3", "4", "5"))
    m["7"] = m["7interest"] + m["7other"]
    m["8"] = sum(m[k] for k in ("8a", "8b", "8other"))
    m["9"] = m["7"] + m["8"]
    m["10"] = m["6"] - m["9"]
    compare("M1_RETURN_MISMATCH", "M1.10/1120.28", m["10"], data.return_line_28.cents)
    compare("M1_EXEMPT_INTEREST_MISMATCH", "M1.7/K.9", m["7interest"], data.schedule_k_item_9.cents)
    if data.mode == M1Mode.WITH_M3_PART_I:
        compare("M1_M3_BOOK_INCOME_MISMATCH", "M1.1/M3.I.11", m["1"], data.m3_part_i_line_11.cents)
    difference_totals = {kind: 0 for kind in Difference}
    for line in M_FIELDS:
        direction = -1 if line.startswith(("7", "8")) else 1
        for adjustment in data.adjustments[line]:
            difference_totals[adjustment.difference] += direction * adjustment.amount.cents
            if adjustment.difference == Difference.REVIEW and adjustment.amount.cents != 0:
                # Deliberately a conservative internal review requirement, not an IRS rejection rule.
                issues.append(Issue("M1_UNCLASSIFIED_DIFFERENCE", f"M1.{line}"))
    statements = tuple(sorted((line for line in STATEMENT_LINES
                               if opening[line] or closing[line]), key=int))
    return Result(MappingProxyType(opening), MappingProxyType(closing), MappingProxyType(m),
                  MappingProxyType(difference_totals), tuple(issues), statements)

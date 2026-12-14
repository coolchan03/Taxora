"""Trial balance → tax line mapping and book-to-tax reconciliation.

Mapping is data, not rules: a year package (or the preparer) supplies the tax
lines for a form, and a mapping table assigns accounts — or individual splits
— to those lines. This module applies the table, totals each line with a
trace of contributing accounts, and reports anything unmapped or mapped to a
line that does not exist.

The reconciliation walks from book income to tax income through documented
permanent and temporary tax-only adjustments, and checks that the result
equals the income computed from the adjusted tax balances. It does not decide
where items go on Schedule M-1/M-3; that is a rule for the engine.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping

from .diagnostics import Diagnostic, Severity
from .integrations.aera import TaxAdjustment, tax_balances
from .money import Money

__all__ = ["TaxLine", "MappingRule", "MappingTable", "MappedLine", "map_balances", "Reconciliation",
           "reconcile_book_to_tax", "MappingError"]


class MappingError(ValueError):
    pass


@dataclass(frozen=True)
class TaxLine:
    code: str  # e.g. "1065.1a"
    description: str
    statement: str  # "income" or "balance"

    def __post_init__(self) -> None:
        if self.statement not in {"income", "balance"}:
            raise MappingError("statement must be 'income' or 'balance'")


@dataclass(frozen=True)
class MappingRule:
    line: str
    account_id: str | None = None
    split_id: str | None = None
    account_prefix: str | None = None  # e.g. "6" maps every 6xxx account

    def __post_init__(self) -> None:
        if sum(x is not None for x in (self.account_id, self.split_id, self.account_prefix)) != 1:
            raise MappingError("a mapping rule names exactly one of account_id, split_id, account_prefix")

    @property
    def priority(self) -> int:
        return 0 if self.split_id else 1 if self.account_id else 2


class MappingTable:
    """Rules resolve split → account → longest prefix."""

    def __init__(self, rules: Iterable[MappingRule] = ()) -> None:
        self.rules: list[MappingRule] = []
        for r in rules:
            self.add(r)

    def add(self, rule: MappingRule) -> None:
        for r in self.rules:
            if (r.account_id, r.split_id, r.account_prefix) == (rule.account_id, rule.split_id, rule.account_prefix):
                raise MappingError(f"duplicate mapping for {rule}")
        self.rules.append(rule)

    def resolve(self, account_id: str, split_id: str | None = None) -> str | None:
        if split_id:
            for r in self.rules:
                if r.split_id == split_id:
                    return r.line
        for r in self.rules:
            if r.account_id == account_id:
                return r.line
        prefixes = [r for r in self.rules if r.account_prefix and account_id.startswith(r.account_prefix)]
        if prefixes:
            return max(prefixes, key=lambda r: len(r.account_prefix)).line
        return None

    def to_json(self) -> list[dict]:
        return [{k: v for k, v in vars(r).items() if v is not None} for r in self.rules]

    @classmethod
    def from_json(cls, data: list[dict]) -> "MappingTable":
        return cls(MappingRule(**d) for d in data)


@dataclass
class MappedLine:
    line: TaxLine
    amount: Money = field(default_factory=Money.zero)
    sources: list[tuple[str, str | None, Money]] = field(default_factory=list)  # (account, split, amount)


def map_balances(balances: Mapping[str, Money], table: MappingTable, lines: Iterable[TaxLine],
                 splits: Mapping[str, Mapping[str, Money]] | None = None) -> tuple[dict[str, MappedLine], list[Diagnostic]]:
    """Total net balances (debit positive) onto tax lines.

    ``splits`` optionally gives, per account, the split amounts; splits are
    mapped individually and must add up to the account balance.
    """
    by_code = {l.code: l for l in lines}
    out: dict[str, MappedLine] = {}
    diags: list[Diagnostic] = []

    def post(account: str, split: str | None, amount: Money) -> None:
        code = table.resolve(account, split)
        target = f"accounts/{account}" + (f"/{split}" if split else "")
        if code is None:
            if amount:
                diags.append(Diagnostic("MAP_UNMAPPED", Severity.ERROR, f"{target} ({amount}) is not mapped to a tax line", target))
            return
        if code not in by_code:
            diags.append(Diagnostic("MAP_UNKNOWN_LINE", Severity.CRITICAL, f"{target} maps to unknown line {code}", target))
            return
        ml = out.setdefault(code, MappedLine(by_code[code]))
        ml.amount = ml.amount + amount
        ml.sources.append((account, split, amount))

    for account in sorted(balances):
        amount = balances[account]
        account_splits = (splits or {}).get(account)
        if account_splits:
            total = Money.sum(account_splits.values())
            if total != amount:
                diags.append(Diagnostic("MAP_SPLITS", Severity.CRITICAL,
                                        f"splits of {account} total {total}, account is {amount}", f"accounts/{account}"))
                continue
            for split in sorted(account_splits):
                post(account, split, account_splits[split])
        else:
            post(account, None, amount)
    total = Money.sum(m.amount for m in out.values())
    unmapped = Money.sum(balances.values()) - total
    if unmapped and not any(d.severity >= Severity.ERROR for d in diags):
        diags.append(Diagnostic("MAP_OUT_OF_BALANCE", Severity.CRITICAL, f"mapped lines differ from balances by {unmapped}", "mapping"))
    return out, diags


@dataclass
class Reconciliation:
    book_income: Money
    permanent: list[TaxAdjustment]
    temporary: list[TaxAdjustment]
    tax_income: Money

    def to_json(self) -> dict:
        def adj(a: TaxAdjustment) -> dict:
            return {"id": a.adjustment_id, "account": a.account_id, "amount": a.amount.to_json(), "reason": a.reason,
                    "citation": a.citation}

        return {"book_income": self.book_income.to_json(), "permanent": [adj(a) for a in self.permanent],
                "temporary": [adj(a) for a in self.temporary], "tax_income": self.tax_income.to_json()}


def _income(balances: Mapping[str, Money], income_accounts: set[str]) -> Money:
    # Net debit balances are expenses, net credits are revenue: income = -(sum of nets).
    return -Money.sum(balances[a] for a in income_accounts if a in balances)


def reconcile_book_to_tax(books: Mapping[str, Money], adjustments: Iterable[TaxAdjustment],
                          table: MappingTable, lines: Iterable[TaxLine]) -> tuple[Reconciliation, list[Diagnostic]]:
    adjustments = list(adjustments)
    by_code = {l.code: l for l in lines}
    income_accounts = {a for a in books if (code := table.resolve(a)) in by_code and by_code[code].statement == "income"}
    diags: list[Diagnostic] = []
    for adj in adjustments:
        if adj.account_id not in income_accounts:
            diags.append(Diagnostic("RECON_BALANCE_SHEET_ADJ", Severity.INFO,
                                    f"tax adjustment {adj.adjustment_id} is on a balance-sheet account and does not change income",
                                    f"adjustments/{adj.adjustment_id}"))
    book_income = _income(books, income_accounts)
    walked = book_income - Money.sum(a.amount for a in adjustments if a.account_id in income_accounts)
    direct = _income(tax_balances(books, adjustments), income_accounts)
    if walked != direct:
        diags.append(Diagnostic("RECON_MISMATCH", Severity.CRITICAL, f"reconciliation {walked} != tax balances {direct}", "reconciliation"))
    rec = Reconciliation(book_income,
                         [a for a in adjustments if a.kind == "permanent"],
                         [a for a in adjustments if a.kind == "temporary"],
                         direct)
    return rec, diags

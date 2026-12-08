"""Balance-sheet and trial-balance balancing checks with a difference report.

Pure arithmetic on exact Decimal money. Nothing is inferred: a missing or invalid amount
raises instead of being treated as zero.
"""
from dataclasses import dataclass, field
from decimal import Decimal

from taxora.diagnostics import DiagnosticError, Target, make
from taxora.money import money


@dataclass(frozen=True)
class BalanceResult:
    balanced: bool
    left_total: Decimal
    right_total: Decimal
    difference: Decimal  # left_total - right_total
    messages: tuple = field(default_factory=tuple)
    diagnostics: tuple = field(default_factory=tuple)


def _amounts(accounts: dict, *, form: str) -> dict:
    if not isinstance(accounts, dict):
        raise DiagnosticError(make("blocker", form, "accounts",
                                   "Accounts must be a mapping of account name to amount.",
                                   "Provide each account side as a mapping of names to reviewed amounts."))
    out = {}
    for name, value in accounts.items():
        if value is None:
            raise DiagnosticError(make("blocker", form, str(name),
                                       f"Missing amount for {name!r}.",
                                       "Enter the reviewed account amount, using 0.00 when applicable."))
        try:
            out[name] = money(value)
        except (TypeError, ValueError):
            raise DiagnosticError(make("blocker", form, str(name),
                                       f"Invalid amount for {name!r}.",
                                       "Enter a finite decimal amount with no more than two cents digits."))
    return out


def _total(amounts: dict) -> Decimal:
    return sum(amounts.values(), Decimal("0.00"))


def check_balance_sheet(assets: dict, liabilities: dict, equity: dict) -> BalanceResult:
    """Assets must equal liabilities plus equity. Difference is reported with account names."""
    a, l, e = (_amounts(assets, form="Balance sheet"),
               _amounts(liabilities, form="Balance sheet"),
               _amounts(equity, form="Balance sheet"))
    left = _total(a)
    right = _total(l) + _total(e)
    diff = left - right
    if diff == 0:
        return BalanceResult(True, left, right, diff)
    text = (
        f"Balance sheet does not balance: assets {left} vs liabilities plus equity {right}; "
        f"difference {diff}. Check the opening balances and the accounts listed for this side."
    )
    diag = make("blocker", "Balance sheet", "assets vs liabilities plus equity", text,
                "Correct the opening balances so assets equal liabilities plus equity.",
                Target("balance_sheet", "opening_balances"))
    return BalanceResult(False, left, right, diff, (text,), (diag,))


def check_trial_balance(debits: dict, credits: dict) -> BalanceResult:
    """Total debits must equal total credits. Difference is reported."""
    d, c = _amounts(debits, form="Trial balance"), _amounts(credits, form="Trial balance")
    left = _total(d)
    right = _total(c)
    diff = left - right
    if diff == 0:
        return BalanceResult(True, left, right, diff)
    text = (
        f"Trial balance does not balance: debits {left} vs credits {right}; "
        f"difference {diff}. Check the account balances entered on each side."
    )
    diag = make("blocker", "Trial balance", "debits vs credits", text,
                "Correct the account balances so total debits equal total credits.",
                Target("trial_balance", "account_balances"))
    return BalanceResult(False, left, right, diff, (text,), (diag,))

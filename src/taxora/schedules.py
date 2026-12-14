"""Balance sheet and capital roll-forward checks (Schedule L, M-2 style).

Which lines are assets, liabilities and equity, and which lines make up the
capital roll-forward, come from the form's year package. These checks only
prove the arithmetic and the year-to-year continuity.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .diagnostics import Diagnostic, Severity
from .money import Money

__all__ = ["BalanceSheet", "check_balance_sheet", "CapitalRollforward", "check_capital"]


@dataclass(frozen=True)
class BalanceSheet:
    assets: Mapping[str, Money]
    liabilities: Mapping[str, Money]
    equity: Mapping[str, Money]

    def totals(self) -> tuple[Money, Money, Money]:
        return (Money.sum(self.assets.values()), Money.sum(self.liabilities.values()),
                Money.sum(self.equity.values()))


def check_balance_sheet(beginning: BalanceSheet, ending: BalanceSheet,
                        prior_ending: BalanceSheet | None = None) -> list[Diagnostic]:
    d: list[Diagnostic] = []
    for label, sheet in (("beginning", beginning), ("ending", ending)):
        a, l, e = sheet.totals()
        if a != l + e:
            d.append(Diagnostic("BS_OUT_OF_BALANCE", Severity.CRITICAL,
                                f"The {label} balance sheet is out by {a - l - e}.", f"schedule_l/{label}"))
    if prior_ending is not None:
        for part in ("assets", "liabilities", "equity"):
            now, before = getattr(beginning, part), getattr(prior_ending, part)
            for line in sorted(set(now) | set(before)):
                if now.get(line, Money(0)) != before.get(line, Money(0)):
                    d.append(Diagnostic("BS_CONTINUITY", Severity.ERROR,
                                        f"Beginning {line} is {now.get(line, Money(0))} but last year ended at "
                                        f"{before.get(line, Money(0))}.", f"schedule_l/beginning/{line}"))
    return d


@dataclass(frozen=True)
class CapitalRollforward:
    beginning: Money
    increases: Mapping[str, Money]  # e.g. income, contributions
    decreases: Mapping[str, Money]  # e.g. losses, distributions
    ending: Money

    def computed_ending(self) -> Money:
        return self.beginning + Money.sum(self.increases.values()) - Money.sum(self.decreases.values())


def check_capital(roll: CapitalRollforward, balance_sheet_equity: Money | None = None,
                  prior_ending: Money | None = None) -> list[Diagnostic]:
    d: list[Diagnostic] = []
    if roll.computed_ending() != roll.ending:
        d.append(Diagnostic("CAPITAL_ROLL", Severity.CRITICAL,
                            f"Capital rolls to {roll.computed_ending()} but ending capital is {roll.ending}.",
                            "schedule_m2"))
    if balance_sheet_equity is not None and balance_sheet_equity != roll.ending:
        d.append(Diagnostic("CAPITAL_VS_BS", Severity.ERROR,
                            f"Ending capital {roll.ending} differs from balance sheet equity {balance_sheet_equity}.",
                            "schedule_m2"))
    if prior_ending is not None and prior_ending != roll.beginning:
        d.append(Diagnostic("CAPITAL_CONTINUITY", Severity.ERROR,
                            f"Beginning capital {roll.beginning} differs from last year's ending {prior_ending}.",
                            "schedule_m2"))
    return d

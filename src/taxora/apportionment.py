"""State apportionment mechanics.

Which factors a state uses, their weights, how a factor with nothing
everywhere is treated and how many places the result keeps are state
rules: they come from the year package as an :class:`ApportionmentFormula`
with its citation. This module only applies them exactly. Sourcing rules
(throwback, market-based sourcing and the like) decide the in-state
amounts before they get here.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Mapping

from .diagnostics import Diagnostic, Severity
from .money import Money

__all__ = ["ApportionmentFormula", "Factor", "apportion", "ApportionmentError"]


class ApportionmentError(ValueError):
    pass


@dataclass(frozen=True)
class ApportionmentFormula:
    jurisdiction: str
    tax_year: int
    weights: Mapping[str, Decimal]  # e.g. {"property": 1, "payroll": 1, "sales": 2}
    citation: str
    places: int = 6  # decimal places kept in the apportionment fraction
    zero_everywhere: str = "exclude"  # "exclude" drops the factor; "error" stops

    def __post_init__(self) -> None:
        if not self.citation.strip():
            raise ApportionmentError("an apportionment formula needs a citation")
        if not self.weights or any(w <= 0 for w in self.weights.values()):
            raise ApportionmentError("weights must be positive")
        if self.zero_everywhere not in {"exclude", "error"}:
            raise ApportionmentError("zero_everywhere must be 'exclude' or 'error'")


@dataclass(frozen=True)
class Factor:
    in_state: Money
    everywhere: Money


def apportion(formula: ApportionmentFormula, factors: Mapping[str, Factor],
              income: Money | None = None) -> tuple[Decimal | None, Money | None, list[Diagnostic]]:
    """Return the apportionment fraction, the apportioned income (when
    ``income`` is given) and diagnostics. ``None`` means it can't be worked
    out; it is never replaced by zero."""
    target = f"apportionment/{formula.jurisdiction}/{formula.tax_year}"
    diags: list[Diagnostic] = []

    def stop(code: str, msg: str) -> tuple[None, None, list[Diagnostic]]:
        diags.append(Diagnostic(code, Severity.CRITICAL, msg, target, citation=formula.citation))
        return None, None, diags

    for name in formula.weights:
        if name not in factors:
            return stop("APPORTION_MISSING_FACTOR", f"The {name} factor has not been entered.")
    for name in factors:
        if name not in formula.weights:
            diags.append(Diagnostic("APPORTION_UNUSED_FACTOR", Severity.WARNING,
                                    f"The {name} factor is not part of this formula.", target))
    num, den = Decimal(0), Decimal(0)
    for name, weight in formula.weights.items():
        f = factors[name]
        if f.in_state < Money(0) or f.everywhere < Money(0):
            return stop("APPORTION_NEGATIVE", f"The {name} factor has a negative amount.")
        if f.in_state > f.everywhere:
            return stop("APPORTION_EXCEEDS", f"In-state {name} is more than {name} everywhere.")
        if f.everywhere == Money(0):
            if formula.zero_everywhere == "error":
                return stop("APPORTION_ZERO_FACTOR", f"The {name} factor is zero everywhere.")
            diags.append(Diagnostic("APPORTION_FACTOR_DROPPED", Severity.INFO,
                                    f"The {name} factor is zero everywhere and is left out.", target,
                                    citation=formula.citation))
            continue
        num += weight * f.in_state.ratio(f.everywhere)
        den += weight
    if den == 0:
        return stop("APPORTION_NO_FACTORS", "Every factor is zero everywhere.")
    fraction = (num / den).quantize(Decimal(1).scaleb(-formula.places), ROUND_HALF_UP)
    apportioned = (income * fraction).round_cents() if income is not None else None
    return fraction, apportioned, diags

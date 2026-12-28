"""Partner outside basis roll-forward workpaper for Form 1065 partners. ROUGH DRAFT.

Sources (read-only, references/federal/irs/2025):
  - i1065sk1--2025.pdf: Schedule K-1 instructions. Item K1 = partner share of nonrecourse,
    qualified nonrecourse and other recourse liabilities (beginning and end), used for the adjusted
    basis of the partnership interest. Item L = tax-basis capital account (contributions, share of
    tax net income or loss, withdrawals and distributions, other increases and decreases).
Not cited here (no source in references): the section 704(d) loss limit mechanics. An ending basis
below zero is therefore reported as a blocker for review, not allowed or disallowed by this module.
All amounts are exact Decimal money; blank inputs are refused, never zeroed.
"""
from decimal import Decimal

from taxora.diagnostics import make
from taxora.money import money
from .diagnostics import refuse

FORM = "Form 1065 outside basis"
ZERO = Decimal("0.00")
REQUIRED = (
    "beginning_basis", "cash_contributed", "property_contributed_basis",
    "share_ordinary_income", "share_separately_stated_income",
    "share_ordinary_loss", "share_separately_stated_loss",
    "cash_distributions", "property_distributions_basis",
    "liabilities_increase", "liabilities_decrease",
)


def _amt(key: str, inputs: dict) -> Decimal:
    if key not in inputs or inputs[key] is None:
        raise refuse(FORM, 'n/a', f"Missing outside basis input: {key}; enter 0 if none.", f"Missing outside basis input: {key}; enter 0 if none.")
    return money(str(inputs[key]))


def outside_basis_rollforward(inputs: dict) -> dict:
    """Return the roll-forward lines and ending outside basis for one partner-year."""
    v = {k: _amt(k, inputs) for k in REQUIRED}
    for k in ("cash_contributed", "property_contributed_basis", "cash_distributions",
              "property_distributions_basis", "liabilities_increase", "liabilities_decrease"):
        if v[k] < ZERO:
            raise refuse(FORM, 'n/a', f"Outside basis input {k} must not be negative; enter as positive.", f"Outside basis input {k} must not be negative; enter as positive.")
    increases = (v["cash_contributed"] + v["property_contributed_basis"]
                 + v["share_ordinary_income"] + v["share_separately_stated_income"]
                 + v["liabilities_increase"])
    decreases = (v["cash_distributions"] + v["property_distributions_basis"]
                 + v["share_ordinary_loss"] + v["share_separately_stated_loss"]
                 + v["liabilities_decrease"])
    ending = v["beginning_basis"] + increases - decreases
    return {"increases": increases, "decreases": decreases, "ending_basis": ending}


def tie_ending_basis(result: dict) -> list:
    if result["ending_basis"] >= ZERO:
        return []
    return [make(
        "blocker", FORM, "Ending outside basis",
        f"Computed ending outside basis {result['ending_basis']} is negative.",
        "Review the partner's losses and distributions before filing; no loss limit is applied here.",
    )]

"""Corporate NOL carryover roll-forward for Form 1120 line 29a (review-only).

Limit rule quoted from the printed 2025 Instructions for Form 1120, line 29a
(https://www.irs.gov/pub/irs-prior/i1120--2025.pdf, sha256 49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358):
the NOL deduction for 2025 cannot exceed 80% of taxable income computed without the NOL, 199A and 250 deductions.
Generated NOL is the loss arising this year (line 30 zero or less). Carryover period is not
computed here: the pinned text does not state it, so expiry is not modeled and must be verified
before any carryover older than the current year is used. Exact cents.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money
from taxora.diagnostics import DiagnosticError, make


class NOLDiagnosticError(DiagnosticError):
    """Backward-compatible structured refusal for Form 1120 line 29a."""


def _refused(line, message, fix):
    raise NOLDiagnosticError(make("blocker", "Form 1120", line, message, fix))


def roll_forward(*, prior_balance, base, generated) -> dict:
    prior = money(prior_balance)
    gen = money(generated)
    if prior < 0 or gen < 0:
        _refused("29a", "Prior NOL balance and generated NOL cannot be negative.",
                 "Enter nonnegative reviewed NOL amounts for Form 1120 line 29a.")
    base_v = money(base)
    limit = (max(base_v, Decimal("0.00")) * Decimal("0.80")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    used = min(prior, limit)
    carry = prior - used + gen
    return {"limit": limit, "used": used, "carryover_out": carry}


def roll_forward_years(*, prior_balance, years) -> dict:
    """Roll a reviewed NOL balance through an ordered sequence of tax years.

    Each row is an explicit ``tax_year``, ``base`` and ``generated`` amount.
    No years are inferred and no carryback is performed; callers must provide
    the complete consecutive review window before using the proposal.
    """
    if not isinstance(years, list) or not years:
        _refused("29a", "At least one NOL carryforward year is required.",
                 "Provide the complete reviewed consecutive-year NOL window.")
    balance = money(prior_balance)
    if balance < 0:
        _refused("29a", "Prior NOL balance cannot be negative.",
                 "Enter a nonnegative reviewed beginning NOL balance.")
    previous = None
    rows = []
    for row in years:
        if not isinstance(row, dict) or set(row) != {"tax_year", "base", "generated"}:
            _refused("29a", "Each NOL year must contain tax_year, base and generated.",
                     "Provide exactly the reviewed tax year, base and generated NOL amount.")
        year = row["tax_year"]
        if type(year) is not int or (previous is not None and year != previous + 1):
            _refused("29a", "NOL carryforward years must be consecutive integers.",
                     "Add the missing reviewed year or split the carryforward window.")
        outcome = roll_forward(prior_balance=f"{balance:.2f}", base=row["base"], generated=row["generated"])
        rows.append({"tax_year": year, **outcome})
        balance = outcome["carryover_out"]
        previous = year
    return {"years": rows, "carryover_out": balance}

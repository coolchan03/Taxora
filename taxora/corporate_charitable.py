"""Form 1120 line 19 charitable contributions: 10% limit with 5-year carryover (review-only).

Printed rule, 2025 Instructions for Form 1120, "Line 19. Charitable Contributions"
(https://www.irs.gov/pub/irs-prior/i1120--2025.pdf, sha256 49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358):
the limit is 10% of taxable income computed without regard to contributions, line 29b special
deductions, section 249 and NOL carrybacks; where an NOL carryover applies, the 10% limit is applied
to taxable income after the NOL deduction. Excess carries over 5 tax years.
Not tracked here: which carryover year each dollar came from (the 5-year expiry). Pass the
carryover that is still available. Exact cents.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money
from taxora.diagnostics import DiagnosticError, make

TEN_PERCENT = Decimal("0.10")


class CharitableDiagnosticError(DiagnosticError):
    """Line-19 refusal carrying a structured diagnostic."""
    def __init__(self, diagnostic):
        super().__init__(diagnostic)


def _rollforward_refused(line, message, fix):
    raise CharitableDiagnosticError(make("blocker", "Form 1120", line, message, fix))


def charitable_limit(*, taxable_before_contributions, nol_carryover, contributions, carryforward_in) -> dict:
    base_raw = money(taxable_before_contributions)
    nol = money(nol_carryover)
    c = money(contributions)
    cf = money(carryforward_in)
    if c < 0 or cf < 0 or nol < 0:
        raise CharitableDiagnosticError(make(
            "blocker", "Form 1120", "19",
            "Contributions, charitable carryover and NOL inputs cannot be negative.",
            "Enter nonnegative reviewed amounts for Form 1120 line 19 and the related carryover/NOL inputs."))
    base = max(Decimal("0.00"), base_raw - nol)
    limit = (base * TEN_PERCENT).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    available = c + cf
    deductible = min(available, limit)
    carry_out = available - deductible
    return {"limit": limit, "deductible": deductible, "carryforward_out": carry_out}


def charitable_rollforward(years) -> dict:
    """Apply the reviewed charitable carryforward through consecutive years.

    The caller supplies new contributions and NOL inputs for each year; the
    prior year's calculated carryforward is the only carryforward input used.
    The detailed five-year source-vintage schedule remains outside this model.
    """
    if not isinstance(years, list) or not years:
        _rollforward_refused("19", "Charitable rollforward requires at least one tax year.",
                             "Provide at least one consecutive reviewed tax-year row.")
    carryforward = Decimal("0.00")
    previous_year = None
    rows = []
    required = {"taxable_before_contributions", "nol_carryover", "contributions"}
    for entry in years:
        if not isinstance(entry, dict) or type(entry.get("tax_year")) is not int:
            _rollforward_refused("19", "Each charitable rollforward row needs an integer tax_year.",
                                 "Enter an integer tax year on every charitable rollforward row.")
        year = entry["tax_year"]
        if previous_year is not None and year != previous_year + 1:
            _rollforward_refused("19", "Charitable rollforward years must be consecutive.",
                                 "Add the missing tax-year rows or correct the year sequence.")
        if not required.issubset(entry) or "carryforward_in" in entry:
            _rollforward_refused("19", "Rollforward rows must provide new inputs without carryforward_in.",
                                 "Provide only new reviewed inputs; the prior calculated carryforward is supplied automatically.")
        row = charitable_limit(carryforward_in=f"{carryforward:.2f}", **{k: entry[k] for k in required})
        rows.append({"tax_year": year, "carryforward_in": carryforward, **row})
        carryforward = row["carryforward_out"]
        previous_year = year
    return {"years": rows, "ending_carryforward": carryforward}

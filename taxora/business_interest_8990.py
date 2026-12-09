"""Form 8990 (Limitation on Business Interest Expense), 2025, non-pass-through core.

Sources: printed 2025 Form 8990 (https://www.irs.gov/pub/irs-prior/f8990--2025.pdf,
sha256 60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5) and the 2025
Instructions for Form 8990 (https://www.irs.gov/pub/irs-prior/i8990--2025.pdf,
sha256 001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3): applicable percentage
30%; small business gross receipts test $31 million average over three prior years.
Lines 7-15 (additions) and 17-20 (reductions) are entered as positive amounts and combined
into lines 16, 21 and 22 as printed. Pass-through amounts (lines 12, 15, 19) are inputs only; their
computation is not built here. Lines 23-25 and 33-46 (excess carryforward schedules) are not built.
Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money
from taxora.diagnostics import DiagnosticError, make

SMALL_BUSINESS_LIMIT = Decimal("31000000")
APPLICABLE_PERCENTAGE = Decimal("0.30")


class Form8990Error(DiagnosticError):
    """Backward-compatible structured refusal for a Form 8990 input."""
    pass


class Form8990DiagnosticError(DiagnosticError):
    """Backward-compatible structured refusal for a Form 8990 input."""
    pass


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _refused(line, message, fix):
    raise Form8990Error(make("blocker", "Form 8990", line, message, fix))


ADDITION_LINES = ("7", "8", "9", "10", "11", "12", "13", "14", "15")
REDUCTION_LINES = ("17", "18", "19", "20")


def form8990(*, current_bie, carryforward, taxable_income, avg_gross_receipts, bii, floor_plan, adjustments) -> dict:
    for k, v in adjustments.items():
        if k not in ADDITION_LINES and k not in REDUCTION_LINES:
            _refused(k, f"Form 8990 line {k} is not an adjustment line.",
                     "Enter only reviewed adjustment lines 7-15 or 17-20.")
        if money(v) < 0:
            _refused(k, f"Form 8990 line {k} must be entered as a positive amount.",
                     "Enter a nonnegative reviewed adjustment amount.")
    bie = money(current_bie)
    cf = money(carryforward)
    fp = money(floor_plan)
    if min(bie, cf, fp) < 0:
        raise Form8990DiagnosticError(make(
            "blocker", "Form 8990", "7",
            "Business interest, carryforward and floor-plan interest inputs cannot be negative.",
            "Enter nonnegative reviewed amounts for the Form 8990 interest lines."))
    line5 = bie + cf + Decimal("0") + fp
    line6 = money(taxable_income)                              # tentative taxable income
    line16 = sum((money(adjustments.get(k, "0")) for k in ADDITION_LINES), Decimal("0"))
    line21 = sum((money(adjustments.get(k, "0")) for k in REDUCTION_LINES), Decimal("0"))
    line22 = line6 + line16 - line21                           # adjusted taxable income
    ati = max(Decimal("0"), line22)
    line26 = _q(ati * APPLICABLE_PERCENTAGE)
    line27 = money(bii)
    line29 = line26 + line27 + fp
    small = money(avg_gross_receipts) <= SMALL_BUSINESS_LIMIT
    if small:
        line30 = line5
    else:
        line30 = min(line5, line29)
    line31 = max(Decimal("0"), line5 - line30)
    f = lambda d: f"{d:.2f}"
    return {"line5": f(line5), "line16": f(line16), "line21": f(line21), "line22": f(line22),
            "line26": f(line26), "line29": f(line29), "line30": f(line30),
            "line31": f(line31), "carryforward_out": f(line31), "small_business": small}


def form8990_rollforward(years) -> dict:
    """Compute a reviewed, consecutive-year carryforward chain.

    Each entry supplies ``tax_year`` and the keyword inputs accepted by
    :func:`form8990`, except ``carryforward``.  The returned year rows retain
    the calculated Form 8990 lines plus explicit beginning and ending balances.
    """
    if not isinstance(years, list) or not years:
        _refused("rollforward", "Form 8990 rollforward requires at least one tax year.",
                 "Provide at least one reviewed tax-year row.")
    carryforward = Decimal("0.00")
    previous_year = None
    rows = []
    required = {"current_bie", "taxable_income", "avg_gross_receipts", "bii",
                "floor_plan", "adjustments"}
    for entry in years:
        if not isinstance(entry, dict) or type(entry.get("tax_year")) is not int:
            _refused("rollforward", "Each Form 8990 rollforward row needs an integer tax_year.",
                     "Provide an integer tax year for every row.")
        year = entry["tax_year"]
        if previous_year is not None and year != previous_year + 1:
            _refused("rollforward", "Form 8990 rollforward years must be consecutive.",
                     "Add the missing reviewed year or split the rollforward into separate chains.")
        if not required.issubset(entry) or "carryforward" in entry:
            _refused("rollforward", "Rollforward rows must provide Form 8990 inputs without carryforward.",
                     "Provide the reviewed Form 8990 inputs and let the chain calculate carryforward.")
        beginning = carryforward
        beginning_text = f"{beginning:.2f}"
        row = form8990(carryforward=beginning_text, **{k: entry[k] for k in required})
        row = {"tax_year": year, "carryforward_in": beginning_text, **row}
        carryforward = money(row["carryforward_out"])
        rows.append(row)
        previous_year = year
    return {"years": rows, "ending_carryforward": f"{carryforward:.2f}"}

def review_record(record):
    """Validate and calculate a reviewed Form 8990 record."""
    if not isinstance(record, dict) or set(record) != {"inputs"}:
        _refused("review record", "Form 8990 review requires an inputs field.",
                 "Provide exactly the reviewed Form 8990 inputs.")
    inputs=record["inputs"]
    if not isinstance(inputs, dict):
        _refused("review record", "Form 8990 review inputs must be an object.",
                 "Provide the reviewed Form 8990 input object.")
    try:
        return form8990(**inputs)
    except TypeError:
        _refused("review record", "Form 8990 review inputs do not match supported fields.",
                 "Provide every supported Form 8990 input exactly once.")

"""Form 8941 (2025), Credit for Small Employer Health Insurance Premiums: lines 1-16 and 20, with Worksheets 2, 3, 5, 6.

Sources (pinned): f8941--2025 and i8941 (Instructions for Form 8941 (2025)), data/irs-v1-sources-sha256.json.
  Worksheet 2: line 3 = floor(total hours / 2,080), at least 1 when the result is below one.  25 or more FTEs: credit zero.
  Worksheet 3: line 3 = average wages rounded down to a multiple of $1,000.  $67,000 or more: credit zero.
  line 6 = smaller of 4 and 5; line 7 = 6 x 50% (35% for tax-exempt employers);
  line 8 = line 7 when FTEs <= 10, else Worksheet 5: line 7 - line 7 x ((FTEs - 10) / 15), fraction kept to 3 places or more;
  line 9 = line 8 when average wages <= $33,000, else Worksheet 6: line 8 - line 7 x ((wages - 33,300) / 33,300);
  line 11 = line 4 - line 10, not below zero; line 12 = smaller of 9 and 11; line 16 = 12 + 15;
  line 20 (tax-exempt) = smaller of 16 and 19.
Judgment calls: the form's line 9 test prints $33,000 and Worksheet 6 prints $33,300 in lines 4 and 5; both printed values are used
as printed. The fractions are carried to 6 places and only line results are rounded (cent, half up).
Refused (ValueError): SHOP question A not "yes"; line C "yes" (credit period used or exception); FTEs below 1; any negative
amount; line 5 or line 19 missing when needed; cooperative/estate/trust allocation (lines 17-18 not built); an unreviewed input.
Entered, not computed: line 1 (Worksheet 1), line 4 and 5 totals (Worksheet 4 incl. the average premium tables), line 10, line 15, line 19.
Not built: Worksheet 4 average-premium lookup, Worksheet 7 (line 14 is informational), line 17/18 allocations, Form 3800 transfer.

tax_year=2026: f8941--2026.pdf (sha256 8dee6a9e54ae...), i8941--2026.pdf (sha256 fea71b9a8b51...): $34,000 / $69,000 on lines 3 and 9, $34,100 in
Worksheet 6; every other line is unchanged.
"""
import re
from decimal import ROUND_FLOOR, Decimal

from taxora.diagnostics import refuse
from taxora.money import CENT, money

FORM = "Form 8941"
ZERO = Decimal("0.00")
HOURS_PER_FTE = Decimal(2080)
WAGE_HALF = Decimal(33000)
WAGE_SCALE = Decimal(33300)
WAGE_CUTOFF = Decimal(67000)
FRAC = Decimal("0.000001")
WAGES_BY_YEAR = {2025: (WAGE_HALF, WAGE_SCALE, WAGE_CUTOFF), 2026: (Decimal(34000), Decimal(34100), Decimal(69000))}


def _line(label):
    match = re.search(r"\bline\s+([0-9]+[A-Za-z]?)", label)
    return match.group(1) if match else "n/a"


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse(FORM, _line(label), f"Form 8941 {label} cannot be negative.",
                     f"Enter Form 8941 {label} as zero or a positive amount.")
    return m


def _c(x):
    return x.quantize(CENT, rounding="ROUND_HALF_UP")


def credit(*, shop_yes, prior_credit_year, employees, total_hours, total_wages, premiums_paid, premiums_average,
           tax_exempt, state_subsidies="0", other_entity_credit="0", payroll_taxes=None, allocation=False, reviewed,
           tax_year=2025):
    if type(tax_year) is not int or tax_year not in WAGES_BY_YEAR:
        raise refuse(FORM, "n/a", "Form 8941 is built for 2025 and 2026.", "Use tax year 2025 or 2026.")
    half, scale, cutoff = WAGES_BY_YEAR[tax_year]
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Form 8941 requires an explicitly reviewed input set.",
                     "Review the Worksheet 1 through Worksheet 6 figures, then mark the input set reviewed.")
    if shop_yes is not True:
        raise refuse(FORM, "A", "Form 8941 line A is not 'yes': do not file (see the instructions for an exception).",
                     "Do not file Form 8941 when line A is not 'yes'; read the instructions for an exception.")
    if prior_credit_year is not False:
        raise refuse(FORM, "C", "Form 8941 line C: the credit period limit applies or the answer is missing; not built.",
                     "Check line C with the instructions before claiming the credit; this build does not figure the credit period limit.")
    if allocation:
        raise refuse(FORM, "17-18", "Form 8941 lines 17-18 (cooperative, estate or trust allocation) are not built.",
                     "Remove the allocation input or prepare the lines 17-18 allocation by hand.")
    if isinstance(employees, bool) or not isinstance(employees, int) or employees < 1:
        raise refuse(FORM, "1", "Form 8941 line 1 needs at least one employee.",
                     "Enter at least one employee on line 1.")
    hours = _a("total hours", total_hours)
    fte = int((hours / HOURS_PER_FTE).to_integral_value(rounding=ROUND_FLOOR))
    fte = max(fte, 1)
    r = {"line1": employees, "line2": fte, "tax_year": tax_year}
    if fte >= 25:
        r.update(line12=ZERO, line16=_a("line 15", other_entity_credit))
        return _final(r, tax_exempt, payroll_taxes)
    wages = _a("total wages", total_wages)
    avg = (wages / fte // Decimal(1000)) * Decimal(1000) if wages > 0 else ZERO
    r["line3"] = avg
    if avg >= cutoff:
        r.update(line12=ZERO, line16=_a("line 15", other_entity_credit))
        return _final(r, tax_exempt, payroll_taxes)
    l4, l5 = _a("line 4", premiums_paid), _a("line 5", premiums_average)
    l6 = min(l4, l5)
    l7 = _c(l6 * (Decimal("0.35") if tax_exempt else Decimal("0.50")))
    l8 = l7 if fte <= 10 else _c(l7 - l7 * ((Decimal(fte) - 10) / 15).quantize(FRAC))
    l9 = l8 if avg <= half else _c(l8 - l7 * ((avg - scale) / scale).quantize(FRAC))
    l10 = _a("line 10", state_subsidies)
    l11 = max(ZERO, l4 - l10)
    l12 = min(l9, l11)
    r.update(line4=l4, line5=l5, line6=l6, line7=l7, line8=l8, line9=l9, line10=l10, line11=l11, line12=max(ZERO, l12),
             line16=max(ZERO, l12) + _a("line 15", other_entity_credit))
    return _final(r, tax_exempt, payroll_taxes)


def _final(r, tax_exempt, payroll_taxes):
    if tax_exempt:
        if payroll_taxes is None:
            raise refuse(FORM, "19", "Form 8941 line 19 (payroll taxes) is required for a tax-exempt small employer.",
                         "Enter the payroll taxes paid on line 19 for a tax-exempt small employer.")
        r["line19"] = _a("line 19", payroll_taxes)
        r["line20"] = min(r["line16"], r["line19"])
    return r

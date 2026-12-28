"""Form 1040-ES (2025): 2025 Estimated Tax Worksheet lines 1-15.

Source: 2025 Form 1040-ES (pinned in data/irs-2025-pdf-sha256.json as
f1040es--2025.pdf, sha256 a6e94741c8fc559a668e3d73c5b2680132ad1f54d233782e2af7f2325905cfb7),
page 8 worksheet and instructions; printed line captions in
data/pdf_captions/1040es-2025.captions.json and the visual page review in
data/pdf_field_maps/1040es-2025.json.

Rules used:
- Line 4 tax is figured with the 2025 Tax Rate Schedules: the 2025 brackets from
  taxora.year_rules.rules_for(2025)["brackets"] and the 10/12/22/24/32/35/37 percent
  rates in taxora.individual_regular_tax.RATES (the same published rate schedule used by
  the Form 1040 regular-tax package). Qualified surviving spouse uses the MFJ schedule.
- Line 11c is floored at zero; line 12a is 90% of line 11c, or 66 2/3% for a farmer or
  fisherman, rounded half-up to the cent.
- Line 12b is the 2024 tax, or 110% of it when 2024 AGI was more than $150,000
  ($75,000 when married filing separately for 2025) unless at least two-thirds of 2024
  gross income was from farming or fishing. When there was no 2024 return or the 2024
  tax year was less than 12 full months, pass prior_year_tax=None: line 12b is not
  completed and line 12c is line 12a.
- Line 14a is floored at zero. If line 14a is zero or less, the worksheet stops and no
  estimated payments are required. Otherwise line 14b is line 11c less line 13
  (floored at zero); if line 14b is less than $1,000, the worksheet stops. Otherwise
  line 15 is one quarter of line 14a, rounded half-up, less any 2024 overpayment applied
  to that installment (floored at zero).
- Special prior-year situations (new joint return, or joint-to-separate allocation) are
  not recomputed here; the caller must supply the reviewed 2024 tax figure per the
  printed instructions. The caller also supplies reviewed lines 1, 2a, 2b, 5, 7, 9, 10,
  11b and 13, because those figures come from the taxpayer's own records and other forms.

Not built and refused when needed:
- Pub. 505 Worksheets 2-5 and 2-6 (qualified dividends, net capital gain, foreign earned
  income exclusion or foreign housing deduction) are not built. If the caller has any of
  those items, pass has_preferential_income=True and the reviewed line4_tax override;
  otherwise the ordinary rate-schedule tax is used.
- The Self-Employment Tax and Deduction Worksheet, annualized income installment method,
  fiscal-year payment dates, and 2024 overpayment allocation beyond the first installment
  are not built. Review-only; this module never posts, files or prints a return.
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora import year_rules
from taxora.diagnostics import refuse
from taxora.individual_regular_tax import RATES
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 1040-ES"
CENT = Decimal("0.01")
TAX_YEAR = 2025
SOURCES = {
    "f1040es--2025.pdf": "a6e94741c8fc559a668e3d73c5b2680132ad1f54d233782e2af7f2325905cfb7",
}
_ENTRY_LINES = ("1", "2a", "2b", "5", "7", "9", "10", "11b", "13")
_STATUS = {"single": "single", "mfj": "mfj", "mfs": "mfs", "hoh": "hoh", "qss": "mfj"}
_RATIO_NORMAL = Decimal("0.90")
_RATIO_FARM = Decimal(2) / Decimal(3)


def _check_status(filing_status):
    if type(filing_status) is not str or filing_status not in _STATUS:
        raise refuse(FORM, "Filing status", "Unsupported filing status.",
                     "Use single, mfj, mfs, hoh or qss.")
    return filing_status


def rate_schedule_tax(taxable, filing_status):
    """2025 Tax Rate Schedule tax in dollars on a non-negative taxable amount (dollars)."""
    _check_status(filing_status)
    status = _STATUS[filing_status]
    brackets = year_rules.rules_for(TAX_YEAR)["brackets"][status]
    value = Decimal(str(taxable))
    if value < ZERO:
        raise refuse(FORM, "Line 4", "Taxable income cannot be negative.",
                     "Correct line 3 before figuring the tax.")
    with localcontext(arithmetic_context()):
        tax = ZERO
        lower = Decimal(0)
        for upper, pct in zip(brackets, RATES):
            limit = Decimal(upper)
            if value > lower:
                portion = min(value, limit) - lower
                tax += portion * Decimal(pct) / Decimal(100)
            lower = limit
            if value <= limit:
                break
        else:
            if value > lower:
                tax += (value - lower) * Decimal(RATES[-1]) / Decimal(100)
        return (tax * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP) / Decimal(100)


def _usd(value):
    return f"{value.quantize(CENT, rounding=ROUND_HALF_UP):.2f}"


def _cents(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def estimated_tax(*, filing_status, entries, line4_tax=None, has_preferential_income=False,
                  prior_year_tax=None, prior_year_agi="0", farmer_or_fisherman=False,
                  prior_year_overpayment_applied="0", other_line16_taxes="0", reviewed):
    """Return 2025 Form 1040-ES Estimated Tax Worksheet lines 1-15 and stop flags.

    entries holds the reviewed printed input lines: 1, 2a, 2b, 5, 7, 9, 10, 11b, 13.
    line4_tax overrides the rate-schedule tax on line 3 when the caller has a reviewed
    Pub. 505 Worksheet 2-5/2-6 figure. other_line16_taxes is the "other taxes you expect
    to include in the total on Form 1040 or 1040-SR, line 16" part of printed line 6.
    prior_year_tax=None means no 2024 return or a short 2024 tax year.
    prior_year_overpayment_applied is the 2024 overpayment applied to the first 2025
    installment on line 15. reviewed must be True.
    """
    require_reviewed(FORM, "1", reviewed)
    _check_status(filing_status)
    if type(has_preferential_income) is not bool:
        raise refuse(FORM, "Line 4", "has_preferential_income must be true or false.",
                     "Set it to true only when qualified dividends, net capital gain or a foreign exclusion applies.")
    if type(farmer_or_fisherman) is not bool:
        raise refuse(FORM, "Line 12a", "farmer_or_fisherman must be true or false.",
                     "Set it to true only when at least two-thirds of gross income is from farming or fishing.")
    e = lines(FORM, entries, _ENTRY_LINES)
    overpayment = _cents(amount(FORM, "15", "2024 overpayment applied to the first installment",
                                prior_year_overpayment_applied))
    with localcontext(arithmetic_context()):
        l1 = e["1"]
        l2a = e["2a"]
        l2b = e["2b"]
        l2c = _cents(l2a + l2b)
        l3 = _cents(max(l1 - l2c, ZERO))
        if has_preferential_income and line4_tax is None:
            raise refuse(FORM, "Line 4",
                         "Pub. 505 Worksheets 2-5 and 2-6 for qualified dividends, net capital gain or foreign earned income or housing are not built.",
                         "Pass the reviewed line 4 tax figure as line4_tax, or remove those items.")
        if line4_tax is None:
            l4 = rate_schedule_tax(l3, filing_status)
        else:
            l4 = _cents(amount(FORM, "4", "line 4 tax", line4_tax))
        l5 = e["5"]
        other16 = _cents(amount(FORM, "6", "other taxes included on Form 1040 line 16", other_line16_taxes))
        l6 = _cents(l4 + l5 + other16)
        l7 = e["7"]
        l8 = _cents(max(l6 - l7, ZERO))
        l9 = e["9"]
        l10 = e["10"]
        l11a = _cents(l8 + l9 + l10)
        l11b = e["11b"]
        l11c = _cents(max(l11a - l11b, ZERO))
        ratio = _RATIO_FARM if farmer_or_fisherman else _RATIO_NORMAL
        l12a = _cents(l11c * ratio)
        prior_tax = None
        if prior_year_tax is not None:
            prior_tax = amount(FORM, "12b", "2024 tax", prior_year_tax)
        prior_agi = amount(FORM, "12b", "2024 AGI", prior_year_agi)
        if prior_tax is None and prior_agi != ZERO:
            raise refuse(FORM, "Line 12b", "A 2024 AGI was entered without the 2024 tax.",
                         "Enter prior_year_tax, or leave the 2024 AGI at zero when there was no 2024 return.")
        if prior_tax is None:
            l12b = None
            l12c = l12a
        else:
            threshold = Decimal("75000") if filing_status == "mfs" else Decimal("150000")
            high = prior_agi > threshold and not farmer_or_fisherman
            l12b = _cents(prior_tax * Decimal("1.10")) if high else _cents(prior_tax)
            l12c = min(l12a, l12b)
        l13 = e["13"]
        result_14a = l12c - l13
        check_14a_yes = result_14a <= ZERO
        l14a = max(result_14a, ZERO)
        l14b = None
        check_14b_yes = None
        payments_required = False
        l15 = ZERO
        if not check_14a_yes:
            l14b = _cents(max(l11c - l13, ZERO))
            check_14b_yes = l14b < Decimal("1000")
            if not check_14b_yes:
                payments_required = True
                quarter = _cents(l14a / Decimal(4))
                l15 = _cents(max(quarter - overpayment, ZERO))
    return {
        "tax_year": TAX_YEAR,
        "1": _usd(l1), "2a": _usd(l2a), "2b": _usd(l2b), "2c": _usd(l2c), "3": _usd(l3),
        "4": _usd(l4), "5": _usd(l5), "6": _usd(l6), "7": _usd(l7), "8": _usd(l8),
        "9": _usd(l9), "10": _usd(l10), "11a": _usd(l11a), "11b": _usd(l11b), "11c": _usd(l11c),
        "12a": _usd(l12a), "12b": None if l12b is None else _usd(l12b), "12c": _usd(l12c),
        "13": _usd(l13), "14a": _usd(l14a), "14b": None if l14b is None else _usd(l14b),
        "15": _usd(l15),
        "check_14a_yes": check_14a_yes, "check_14b_yes": check_14b_yes,
        "payments_required": payments_required, "tax_rate_schedule": "2025",
        "sources": dict(SOURCES),
    }

"""Form 1120-POL (2025), U.S. Income Tax Return for Certain Political Organizations, lines 1-25.

Sources (pinned, data/irs-2025-pdf-sha256.json): f1120pol--2025.pdf; i1120pol--2025.pdf ("Specified
Taxable Income": $100 specific deduction except newsletter funds; a section 501(c) organization that is
not a political organization uses the smaller of net investment income or exempt-function expenditures;
line 19 zero or less means the form is not required; line 20 is 21% of line 19).

Kinds: "political" (includes a principal campaign committee), "newsletter", "501c".
Refused: a fiscal or other-year return (calendar 2025 only) and Form 8978 adjustments. Line amounts are
reviewed entries; Schedule D, Form 4797, 4562, 3800 and 1118 are prepared separately.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 1120-POL"
RATE = Decimal("0.21")
SOURCES = {
    "f1120pol--2025.pdf": "246ece230ad6d68d6cbb4041bd28c15bdd4f497bcd5d6233907107b99cc7285f",
    "i1120pol--2025.pdf": "d0090797ed3fbb0bd983e781f1dece3c1da2d67c0afdea64c6092ab4cf055050",
}

INCOME = ("1", "2", "3", "4", "5", "6", "7")
DEDUCTIONS = ("9", "10", "11", "12", "13", "14", "15")


def political_return(*, kind, income=None, deductions=None, credits=None, payments=None,
                     net_investment_income=None, exempt_function_spent=None, tax_year=2025, reviewed):
    require_reviewed(FORM, "1", reviewed)
    if tax_year != 2025:
        raise refuse(FORM, "19", "Only calendar year 2025 is built.", "Use the Taxora version for that year.")
    if kind not in ("political", "newsletter", "501c"):
        raise refuse(FORM, "18", "Organization kind is missing.", "Enter political, newsletter or 501c.")
    inc = lines(FORM, income, INCOME, signed=("5", "6", "7"))
    ded = lines(FORM, deductions, DEDUCTIONS)
    cr = lines(FORM, credits, ("21a", "21b", "21c"))
    pay = lines(FORM, payments, ("23a", "23b", "23c", "23d"))
    with localcontext(arithmetic_context()):
        l8 = sum(inc.values(), ZERO)
        l16 = sum(ded.values(), ZERO)
        l17a = l17b = None
        if kind == "501c":
            if net_investment_income is None or exempt_function_spent is None:
                raise refuse(FORM, "17c", "Lines 17a and 17b are both needed for a section 501(c) organization.",
                             "Enter net investment income and the exempt function expenditures.")
            l17a = amount(FORM, "17a", "net investment income", net_investment_income)
            l17b = amount(FORM, "17b", "exempt function expenditures", exempt_function_spent)
            l17c = min(l17a, l17b)
        else:
            if net_investment_income is not None or exempt_function_spent is not None:
                raise refuse(FORM, "17a", "Lines 17a and 17b are only for section 501(c) organizations.",
                             "Remove them or set the kind to 501c.")
            l17c = l8 - l16
        l18 = ZERO if kind == "newsletter" else Decimal("100.00")
        l19 = l17c - l18
        l20 = (max(l19, ZERO) * RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        l21d = sum(cr.values(), ZERO)
        if l21d > l20:
            raise refuse(FORM, "21d", "Credits are more than the income tax.", "Apply each credit limit first.")
        l22 = l20 - l21d
        l23e = sum(pay.values(), ZERO)
    return {"filing_required": l19 > ZERO, **inc, "8": l8, **ded, "16": l16, "17a": l17a, "17b": l17b,
            "17c": l17c, "18": l18, "19": l19, "20": l20, **cr, "21d": l21d, "22": l22, **pay, "23e": l23e,
            "24": max(l22 - l23e, ZERO), "25": max(l23e - l22, ZERO), "sources": dict(SOURCES)}

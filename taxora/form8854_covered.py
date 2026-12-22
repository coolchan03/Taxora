"""Form 8854 (2025): the covered expatriate test only.

Source (pinned, data/irs-niche-2025-pdf-sha256.json): i8854--2025.pdf (covered if average annual net income
tax liability for the 5 prior years is more than $206,000, or net worth is $2 million or more, or compliance
for those years is not certified; dual citizens at birth and minors who expatriated before age 18 1/2, with
the residency limits, escape the first two tests only, and only when they certify).

Not built: the mark-to-market computation, deferred compensation, trusts, balance sheet and the annual form.
The dual-citizen or minor conditions are a reviewed answer. Expatriations in 2025 only.
"""
import datetime
from decimal import Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, require_reviewed

FORM = "Form 8854"
TAX_THRESHOLD = Decimal("206000.00")
NET_WORTH_THRESHOLD = Decimal("2000000.00")
SOURCES = {
    "i8854--2025.pdf": "8a839a9a99e765d8418333431baeed6bf9344963b00a73cb1396c93b2f70f3fc",
}


def covered_expatriate(*, expatriation_date, net_tax_5_years, net_worth, certifies_compliance,
                       dual_citizen_or_minor_exception=False, reviewed):
    require_reviewed(FORM, "Part IV", reviewed)
    try:
        when = datetime.date.fromisoformat(str(expatriation_date))
    except ValueError:
        raise refuse(FORM, "Part I", "Expatriation date must be YYYY-MM-DD.", "Enter the date.")
    if when.year != 2025:
        raise refuse(FORM, "Part I", "Only 2025 expatriations are built.", "Use the Taxora version for that year.")
    if not isinstance(certifies_compliance, bool):
        raise refuse(FORM, "Part IV", "The certification needs a yes or no answer.", "Answer it.")
    if not isinstance(net_tax_5_years, (list, tuple)) or len(net_tax_5_years) != 5:
        raise refuse(FORM, "Part IV", "Five years of net income tax are needed.",
                     "Enter 2020 through 2024, zero for a year with no tax.")
    taxes = [amount(FORM, "Part IV", "net income tax", v) for v in net_tax_5_years]
    worth = amount(FORM, "Part IV", "net worth", net_worth, signed=True)
    with localcontext(arithmetic_context()):
        total = sum(taxes, ZERO)
        over_tax = total > TAX_THRESHOLD * 5
    over_worth = worth >= NET_WORTH_THRESHOLD
    excepted = bool(dual_citizen_or_minor_exception)
    covered = not certifies_compliance or ((over_tax or over_worth) and not excepted)
    return {"total_5_year_tax": total, "tax_test": over_tax, "net_worth_test": over_worth,
            "certification_failed": not certifies_compliance, "covered_expatriate": covered,
            "sources": dict(SOURCES)}

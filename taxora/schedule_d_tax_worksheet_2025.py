"""Schedule D Tax Worksheet (2025), rough draft: the 0%/15%/20% part of the worksheet.

Default chosen: this draft reuses the 2025 preferential-rate arithmetic already in
taxora/individual_regular_tax.preferential_tax (same 0/15/20 band structure as the Schedule D Tax
Worksheet lines for net capital gain and qualified dividends). Caller supplies taxable income,
qualified dividends and net capital gain (Schedule D lines 15 and 16, both gains) in dollars with cents.

Refused, not built: 28% rate gain (Schedule D line 18) and unrecaptured section 1250 gain (line 19)
are nonzero, which needs the 25%/28% worksheet lines; net capital gain of zero or less (no
preferential rate, ordinary tax applies); any filing status outside the table.
Rough draft; no OpenTaxSolver routine for the Schedule D Tax Worksheet in the 2025 package.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.individual_payroll import cents, usd
from taxora.individual_regular_tax import preferential_tax
from taxora.money import money


class ScheduleDTaxWorksheetError(ValueError):
    pass


def _amt(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise ScheduleDTaxWorksheetError(f"Schedule D Tax Worksheet {label}: {exc}") from None
    if v < 0:
        raise ScheduleDTaxWorksheetError(f"Schedule D Tax Worksheet {label} cannot be negative.")
    return v


def tax(*, taxable_income, qualified_dividends="0.00", net_capital_gain, filing_status,
        line18_28pct_gain="0.00", line19_unrecaptured_1250="0.00"):
    if filing_status not in ("single", "hoh", "mfj", "mfs", "qss"):
        raise ScheduleDTaxWorksheetError("Unsupported filing status for the Schedule D Tax Worksheet.")
    if _amt(line18_28pct_gain, "line 18") != 0 or _amt(line19_unrecaptured_1250, "line 19") != 0:
        raise ScheduleDTaxWorksheetError("28% or unrecaptured 1250 gain: that worksheet is not built.")
    ti = _amt(taxable_income, "taxable income")
    qd = _amt(qualified_dividends, "qualified dividends")
    ncg = _amt(net_capital_gain, "net capital gain")
    if ncg <= 0:
        raise ScheduleDTaxWorksheetError("No net capital gain: use the ordinary tax computation instead.")
    # Some of the gain can be taxed at 15% and the rest at 0%; the function applies the band rules.
    total, trace = preferential_tax(cents(str(ti)), cents(str(qd)), cents(str(ncg)), filing_status)
    q = lambda d: Decimal(d).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {"tax": f"{q(Decimal(usd(total))):.2f}", "net_capital_gain": f"{ncg:.2f}",
            "method": "preferential-rate (0/15/20) band arithmetic; 28%/1250 not applicable",
            "schema": "taxora/schedule-d-tax-worksheet-draft/2025", "rough_draft": True, "can_file": False}
